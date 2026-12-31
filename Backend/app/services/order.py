import json
import logging
import secrets
from datetime import UTC, datetime, timedelta
from math import ceil
from typing import Any
from uuid import UUID

from fastapi import BackgroundTasks, Request
from sqlalchemy.exc import IntegrityError

from app.core.errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    TooManyRequestsError,
)
from app.core.request import client_ip
from app.core.security import hash_token
from app.core.text import mask_email
from app.models.enums import AdminAuditAction, FulfillmentStatus, OrderStatus
from app.models.order import Order
from app.repositories.admin import AdminRepository
from app.repositories.catalog_cache import CatalogCacheRepository
from app.repositories.coupon import CouponRepository
from app.repositories.ebook import EbookRepository
from app.repositories.order import (
    OrderAdminFilters,
    OrderAdminRow,
    OrderRepository,
)
from app.repositories.order_rate_limit import OrderRateLimitRepository
from app.repositories.payment_state import PaymentStateRepository
from app.schemas.order import (
    AdminOrderListResponse,
    AdminOrderRead,
    OrderCreate,
    OrderCreateResponse,
    OrderStatusResponse,
)
from app.services.coupon import (
    COUPON_INVALID_MESSAGE,
    compute_coupon_pricing,
    validate_coupon_for_ebook,
)
from app.services.payment_provider import (
    PaymentInitiation,
    PaymentProvider,
    PaymentProviderRegistry,
    ProviderPaymentStatus,
    ProviderStatus,
    WebhookEvent,
)
from app.services.settings import SettingsService
from app.tasks.queue import TaskQueue

logger = logging.getLogger("prebook.orders")

ORDER_CLAIM_TOKEN_TTL = timedelta(minutes=30)
FULFILLMENT_STALE_MINUTES = 30

ALLOWED_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PENDING: frozenset(
        {
            OrderStatus.PAID,
            OrderStatus.FAILED,
            OrderStatus.EXPIRED,
            OrderStatus.MANUAL_REVIEW,
            OrderStatus.REFUNDED,
        }
    ),
    OrderStatus.EXPIRED: frozenset(
        {
            OrderStatus.PAID,
            OrderStatus.FAILED,
            OrderStatus.MANUAL_REVIEW,
            OrderStatus.REFUNDED,
        }
    ),
    OrderStatus.MANUAL_REVIEW: frozenset(
        {
            OrderStatus.PAID,
            OrderStatus.FAILED,
            OrderStatus.REFUNDED,
        }
    ),
    OrderStatus.PAID: frozenset({OrderStatus.REFUNDED}),
    OrderStatus.FAILED: frozenset(),
    OrderStatus.REFUNDED: frozenset(),
}


class OrderService:
    def __init__(
        self,
        order_repository: OrderRepository,
        ebook_repository: EbookRepository,
        settings_service: SettingsService,
        payment_registry: PaymentProviderRegistry,
        rate_limit_repository: OrderRateLimitRepository,
        cache_repository: CatalogCacheRepository,
        task_queue: TaskQueue,
        admin_repository: AdminRepository,
        payment_state_repository: PaymentStateRepository,
        *,
        provider_code: str,
        rate_limit_attempts: int,
        rate_limit_window_seconds: int,
        reconciliation_max_age_minutes: int,
        reconciliation_interval_minutes: int,
        reconciliation_max_interval_minutes: int,
        task_batch_size: int,
        webhook_rate_limit_attempts: int = 600,
        webhook_rate_limit_window_seconds: int = 60,
        coupon_repository: CouponRepository | None = None,
    ) -> None:
        self._order_repository = order_repository
        self._ebook_repository = ebook_repository
        self._settings_service = settings_service
        self._payment_registry = payment_registry
        self._rate_limit_repository = rate_limit_repository
        self._cache_repository = cache_repository
        self._task_queue = task_queue
        self._admin_repository = admin_repository
        self._payment_state_repository = payment_state_repository
        self._provider_code = provider_code
        self._rate_limit_attempts = rate_limit_attempts
        self._rate_limit_window_seconds = rate_limit_window_seconds
        self._reconciliation_max_age_minutes = reconciliation_max_age_minutes
        self._reconciliation_interval_minutes = reconciliation_interval_minutes
        self._reconciliation_max_interval_minutes = reconciliation_max_interval_minutes
        self._task_batch_size = task_batch_size
        self._webhook_rate_limit_attempts = webhook_rate_limit_attempts
        self._webhook_rate_limit_window_seconds = webhook_rate_limit_window_seconds
        self._coupon_repository = coupon_repository

    async def create_order(
        self,
        data: OrderCreate,
        idempotency_key: str | None,
        ip: str,
    ) -> OrderCreateResponse:
        key = self._normalize_idempotency_key(idempotency_key)
        if key is not None:
            existing = await self._order_repository.get_by_idempotency_key(key)
            if existing is not None:
                return self._create_response(existing, data.coupon_code)

        attempts = await self._rate_limit_repository.hit(
            ip,
            self._rate_limit_window_seconds,
        )
        if attempts > self._rate_limit_attempts:
            raise TooManyRequestsError()

        ebook = await self._ebook_repository.get_by_slug(
            data.ebook_slug,
            published_only=True,
        )
        if ebook is None:
            raise NotFoundError("Ebook introuvable.")

        now = datetime.now(UTC)
        original_amount = ebook.price
        discount_amount = 0
        coupon = None
        coupon_code: str | None = None
        if data.coupon_code is not None:
            if self._coupon_repository is None:
                raise BadRequestError(COUPON_INVALID_MESSAGE)
            coupon = await self._coupon_repository.get_by_code(
                data.coupon_code,
                for_update=True,
            )
            if coupon is None:
                raise BadRequestError(COUPON_INVALID_MESSAGE)
            active_uses = await self._coupon_repository.count_active_uses(coupon.id, now)
            coupon = validate_coupon_for_ebook(coupon, ebook.id, active_uses, now)
            pricing = compute_coupon_pricing(original_amount, coupon)
            discount_amount = pricing.discount_amount
            amount = pricing.total
            coupon_code = coupon.code
        else:
            amount = original_amount

        if amount == 0:
            existing_free = await self._order_repository.get_paid_free_for_email(
                ebook.id,
                str(data.buyer_email),
            )
            if existing_free is not None:
                return self._duplicate_free_response(
                    existing_free,
                    original_amount=original_amount,
                    discount_amount=discount_amount,
                    coupon_code=coupon_code,
                    now=now,
                )
            provider_code = "free"
            provider = None
        else:
            settings = await self._settings_service.get_settings()
            if not settings.payments_enabled:
                raise BadRequestError("Les paiements sont temporairement désactivés.")
            provider = self._payment_registry.require(self._provider_code)
            if not data.buyer_phone:
                raise BadRequestError("Numéro de téléphone obligatoire pour le paiement.")
            provider.validate_amount(amount)
            provider_code = provider.code

        claim_token = secrets.token_urlsafe(32)
        order = Order(
            buyer_email=str(data.buyer_email),
            buyer_name=data.buyer_name,
            ebook_id=ebook.id,
            amount=amount,
            original_amount=original_amount,
            discount_amount=discount_amount,
            coupon_id=coupon.id if coupon is not None else None,
            currency="XOF",
            status=OrderStatus.PENDING,
            provider=provider_code,
            idempotency_key=key,
            claim_token_hash=hash_token(claim_token),
            claim_token_expires_at=now + ORDER_CLAIM_TOKEN_TTL,
        )
        try:
            created = await self._order_repository.create(order)
            await self._order_repository.commit()
        except IntegrityError:
            await self._order_repository.rollback()
            if key is not None:
                existing = await self._order_repository.get_by_idempotency_key(key)
                if existing is not None:
                    return self._create_response(existing, coupon_code)
            raise

        logger.info(
            "order_created",
            extra={
                "extra_fields": {
                    "order_id": str(created.id),
                    "provider": provider_code,
                    "amount": created.amount,
                    "email": mask_email(created.buyer_email),
                }
            },
        )

        if amount == 0:
            await self._apply_status(created, OrderStatus.PAID)
            return self._create_response(created, coupon_code, claim_token=claim_token)

        assert provider is not None
        try:
            initiation = await provider.create_payment(
                created,
                buyer_phone=data.buyer_phone,
            )
        except Exception:
            created.status = OrderStatus.FAILED
            created.payment_failure_reason = "payment_creation_failed"
            await self._order_repository.commit()
            logger.warning(
                "order_payment_initiation_failed",
                extra={
                    "extra_fields": {
                        "order_id": str(created.id),
                        "provider": provider.code,
                    }
                },
            )
            raise

        self._apply_initiation(created, initiation)
        await self._order_repository.commit()
        return self._create_response(created, coupon_code, claim_token=claim_token)

    async def get_public_status(self, public_id: UUID) -> OrderStatusResponse:
        order = await self._order_repository.get_by_id(public_id)
        if order is None:
            raise NotFoundError("Commande introuvable.")
        if (
            order.status is OrderStatus.PENDING
            and order.payment_expires_at is not None
            and order.payment_expires_at <= datetime.now(UTC)
        ):
            provider = self._payment_registry.get(order.provider)
            if provider is not None and provider.expires_order_at_ttl:
                await self._reconcile_order(order, final=True)
            else:
                await self._refresh_expired_link(order)
        return self._status_response(order)

    async def handle_webhook(
        self,
        provider_code: str,
        request: Request,
        background_tasks: BackgroundTasks,
    ) -> None:
        if provider_code == "moneyfusion":
            raise NotFoundError("Webhook introuvable.")
        provider = self._payment_registry.require(provider_code)
        if not await provider.verify_webhook(request):
            logger.warning(
                "payment_webhook_rejected",
                extra={"extra_fields": {"provider": provider_code, "reason": "signature"}},
            )
            raise ForbiddenError("Signature de webhook invalide.")
        payload = await self._parse_webhook_body(request)
        event = provider.parse_webhook(payload)
        if event is None:
            logger.warning(
                "payment_webhook_rejected",
                extra={"extra_fields": {"provider": provider_code, "reason": "payload"}},
            )
            raise BadRequestError("Payload de webhook invalide.")
        background_tasks.add_task(self.process_webhook_event, provider, event)

    async def handle_moneyfusion_webhook(
        self,
        secret: str,
        request: Request,
        background_tasks: BackgroundTasks,
    ) -> None:
        provider = self._payment_registry.get("moneyfusion")
        if provider is None or not provider.verify_webhook_path_secret(secret):
            logger.warning(
                "payment_webhook_rejected",
                extra={
                    "extra_fields": {
                        "provider": "moneyfusion",
                        "reason": "path_secret",
                    }
                },
            )
            raise NotFoundError("Webhook introuvable.")
        attempts = await self._rate_limit_repository.hit_webhook(
            client_ip(request),
            self._webhook_rate_limit_window_seconds,
        )
        if attempts > self._webhook_rate_limit_attempts:
            raise TooManyRequestsError()
        payload = await self._parse_webhook_body(request)
        event = provider.parse_webhook(payload)
        if event is None:
            raise BadRequestError("Payload de webhook invalide.")
        background_tasks.add_task(
            self.process_moneyfusion_webhook,
            provider,
            event.order_reference,
        )

    async def process_moneyfusion_webhook(
        self,
        provider: PaymentProvider,
        token: str,
    ) -> None:
        order = await self._order_repository.get_by_provider_reference(
            provider.code,
            token,
            for_update=True,
        )
        if order is None:
            logger.info(
                "payment_webhook_unknown_reference",
                extra={"extra_fields": {"provider": provider.code}},
            )
            return
        if order.status in (OrderStatus.PAID, OrderStatus.REFUNDED):
            return
        try:
            status = await provider.get_status(token)
        except Exception:
            logger.warning(
                "payment_webhook_verification_failed",
                extra={
                    "extra_fields": {
                        "provider": provider.code,
                        "order_id": str(order.id),
                    }
                },
            )
            return
        claimed = await self._payment_state_repository.claim_webhook_event(
            token,
            status.status.value,
        )
        if not claimed:
            return
        if status.status is ProviderPaymentStatus.SUCCEEDED:
            await self._handle_verified_success(order, status)
            return
        if status.status is ProviderPaymentStatus.REFUNDED:
            if OrderStatus.REFUNDED in ALLOWED_TRANSITIONS[order.status]:
                await self._apply_status(order, OrderStatus.REFUNDED)
            return
        if status.status is ProviderPaymentStatus.FAILED:
            if order.status in (
                OrderStatus.PENDING,
                OrderStatus.EXPIRED,
                OrderStatus.MANUAL_REVIEW,
            ):
                self._record_payment_details(
                    order,
                    status.net_amount,
                    status.payment_method,
                )
                order.payment_failure_reason = status.failure_reason
                await self._order_repository.commit()
                logger.info(
                    "payment_failed_attempt",
                    extra={"extra_fields": {"order_id": str(order.id)}},
                )
            if (
                order.payment_expires_at is not None
                and order.payment_expires_at <= datetime.now(UTC)
                and OrderStatus.FAILED in ALLOWED_TRANSITIONS[order.status]
            ):
                await self._apply_status(order, OrderStatus.FAILED)
            return
        if (
            order.payment_expires_at is not None
            and order.payment_expires_at <= datetime.now(UTC)
            and OrderStatus.FAILED in ALLOWED_TRANSITIONS[order.status]
        ):
            await self._apply_status(order, OrderStatus.FAILED)

    async def process_webhook_event(
        self,
        provider: PaymentProvider,
        event: WebhookEvent,
    ) -> None:
        if event.status is None:
            return
        reference = event.transaction_reference or event.order_reference
        claimed = await self._payment_state_repository.claim_webhook_event(
            reference,
            event.status.value,
        )
        if not claimed:
            return
        order = await self._order_repository.get_by_provider_reference(
            provider.code,
            event.order_reference,
            for_update=True,
        )
        if order is None:
            return
        if event.status is ProviderPaymentStatus.SUCCEEDED:
            await self._process_success(order, provider, event)
        elif event.status is ProviderPaymentStatus.FAILED:
            await self._process_failed(order, provider, event)
        elif event.status is ProviderPaymentStatus.REFUNDED:
            await self._process_refund(order, provider, event)

    async def list_admin_orders(
        self,
        filters: OrderAdminFilters,
        page: int,
        page_size: int,
    ) -> AdminOrderListResponse:
        offset = (page - 1) * page_size
        rows = await self._order_repository.list_admin(filters, offset, page_size)
        total = await self._order_repository.count_admin(filters)
        return AdminOrderListResponse(
            items=[self._admin_read(row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
            pages=ceil(total / page_size) if total else 0,
        )

    async def get_admin_order(self, order_id: UUID) -> AdminOrderRead:
        row = await self._order_repository.get_admin_detail(order_id)
        if row is None:
            raise NotFoundError("Commande introuvable.")
        return self._admin_read(row)

    async def admin_refund_order(
        self,
        actor_id: UUID,
        order_id: UUID,
        ip: str | None,
    ) -> AdminOrderRead:
        order = await self._order_repository.get_by_id(order_id, for_update=True)
        if order is None:
            raise NotFoundError("Commande introuvable.")
        if order.status is not OrderStatus.REFUNDED:
            if OrderStatus.REFUNDED not in ALLOWED_TRANSITIONS[order.status]:
                raise ConflictError("Remboursement impossible pour ce statut.")
            await self._apply_status(order, OrderStatus.REFUNDED)
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.ORDER_REFUNDED,
            order.id,
            ip,
        )
        await self._order_repository.commit()
        row = await self._order_repository.get_admin_detail(order_id)
        if row is None:
            raise NotFoundError("Commande introuvable.")
        return self._admin_read(row)

    async def admin_recheck_order(
        self,
        actor_id: UUID,
        order_id: UUID,
        ip: str | None,
    ) -> AdminOrderRead:
        order = await self._order_repository.get_by_id(order_id, for_update=True)
        if order is None:
            raise NotFoundError("Commande introuvable.")
        provider = self._payment_registry.get(order.provider)
        final = order.status is OrderStatus.EXPIRED or (
            order.status is OrderStatus.PENDING
            and provider is not None
            and provider.expires_order_at_ttl
            and order.payment_expires_at is not None
            and order.payment_expires_at <= datetime.now(UTC)
        )
        await self._reconcile_order(order, final=final)
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.ORDER_RECHECKED,
            order.id,
            ip,
        )
        await self._order_repository.commit()
        row = await self._order_repository.get_admin_detail(order_id)
        if row is None:
            raise NotFoundError("Commande introuvable.")
        return self._admin_read(row)

    async def reconcile_payment_orders(self) -> int:
        now = datetime.now(UTC)
        cutoff = now - timedelta(minutes=self._reconciliation_max_age_minutes)
        pending = await self._order_repository.list_pending_created_after(
            cutoff,
            self._task_batch_size,
        )
        expired = await self._order_repository.list_expired_created_after(
            cutoff,
            self._task_batch_size,
        )
        changed = 0
        for order in pending:
            due = await self._payment_state_repository.reconciliation_due(
                order.id,
                now,
                self._reconciliation_interval_minutes,
                self._reconciliation_max_interval_minutes,
            )
            if not due:
                continue
            await self._payment_state_repository.record_reconciliation(order.id, now)
            provider = self._payment_registry.get(order.provider)
            final = (
                provider is not None
                and provider.expires_order_at_ttl
                and order.payment_expires_at is not None
                and order.payment_expires_at <= now
            )
            if await self._reconcile_order(order, final=final):
                changed += 1
        for order in expired:
            if await self._reconcile_order(order, final=True):
                changed += 1
        stale_before = now - timedelta(minutes=FULFILLMENT_STALE_MINUTES)
        for order in await self._order_repository.list_fulfillment_stale(
            stale_before,
            self._task_batch_size,
        ):
            await self._task_queue.enqueue_fulfill_order(order.id)
        return changed

    async def _refresh_expired_link(self, order: Order) -> None:
        provider = self._payment_registry.get(order.provider)
        if provider is None:
            return
        if order.provider_reference:
            try:
                status = await provider.get_status(order.provider_reference)
            except NotFoundError:
                status = None
            except Exception:
                logger.warning(
                    "payment_link_expiration_check_failed",
                    extra={"extra_fields": {"order_id": str(order.id)}},
                )
                status = None
            if status is not None:
                if status.status is ProviderPaymentStatus.SUCCEEDED:
                    await self._handle_verified_success(order, status)
                    return
                if status.status is ProviderPaymentStatus.REFUNDED:
                    await self._apply_status(order, OrderStatus.REFUNDED)
                    return
                if not status.expired and status.status is not ProviderPaymentStatus.CANCELLED:
                    return
        if provider.expires_order_at_ttl:
            await self._reconcile_order(order, final=True)
            return
        try:
            initiation = await provider.create_payment(order)
        except Exception:
            order.status = OrderStatus.FAILED
            order.payment_failure_reason = "payment_link_recreation_failed"
            await self._order_repository.commit()
            logger.warning(
                "order_payment_link_recreation_failed",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
            return
        self._apply_initiation(order, initiation)
        await self._order_repository.commit()
        logger.info(
            "order_payment_link_recreated",
            extra={"extra_fields": {"order_id": str(order.id)}},
        )

    async def _process_success(
        self,
        order: Order,
        provider: PaymentProvider,
        event: WebhookEvent,
    ) -> None:
        if order.status in (OrderStatus.PAID, OrderStatus.REFUNDED):
            return
        verified = await self._verify_success(order, provider, event)
        if verified is None:
            return
        await self._handle_verified_success(order, verified)

    async def _verify_success(
        self,
        order: Order,
        provider: PaymentProvider,
        event: WebhookEvent,
    ) -> ProviderStatus | None:
        if not order.provider_reference:
            return None
        try:
            link = await provider.get_status(order.provider_reference)
        except Exception:
            logger.warning(
                "payment_link_verification_failed",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
            return None
        if link.status is not ProviderPaymentStatus.SUCCEEDED:
            return None
        transaction: ProviderStatus | None = None
        if event.transaction_reference:
            try:
                transaction = await provider.get_transaction(event.transaction_reference)
            except NotFoundError:
                logger.info(
                    "ipay_transaction_lookup_not_found",
                    extra={"extra_fields": {"order_id": str(order.id)}},
                )
            except Exception:
                logger.warning(
                    "ipay_transaction_lookup_failed",
                    extra={"extra_fields": {"order_id": str(order.id)}},
                )
        if transaction is not None:
            if transaction.status is not ProviderPaymentStatus.SUCCEEDED:
                return None
            amount = transaction.amount if transaction.amount is not None else link.amount
        else:
            amount = link.amount
        net_amount = (
            transaction.net_amount
            if transaction is not None and transaction.net_amount is not None
            else event.net_amount
        )
        payment_method = (
            transaction.payment_method
            if transaction is not None and transaction.payment_method is not None
            else event.payment_method
        )
        return ProviderStatus(
            status=ProviderPaymentStatus.SUCCEEDED,
            amount=amount,
            net_amount=net_amount,
            payment_method=payment_method,
        )

    async def _handle_verified_success(
        self,
        order: Order,
        verified: ProviderStatus,
    ) -> None:
        if OrderStatus.PAID not in ALLOWED_TRANSITIONS[order.status]:
            return
        self._record_payment_details(order, verified.net_amount, verified.payment_method)
        amount = verified.amount
        if amount is None or amount < order.amount:
            await self._mark_manual_review(order, amount)
            return
        await self._apply_status(order, OrderStatus.PAID)

    async def _process_failed(
        self,
        order: Order,
        provider: PaymentProvider,
        event: WebhookEvent,
    ) -> None:
        if order.status in (OrderStatus.PAID, OrderStatus.REFUNDED):
            return
        status: ProviderStatus | None = None
        if order.provider_reference:
            try:
                status = await provider.get_status(order.provider_reference)
            except Exception:
                status = None
        if status is not None and status.status is ProviderPaymentStatus.SUCCEEDED:
            await self._handle_verified_success(order, status)
            return
        if status is not None and status.status is ProviderPaymentStatus.REFUNDED:
            if OrderStatus.REFUNDED in ALLOWED_TRANSITIONS[order.status]:
                await self._apply_status(order, OrderStatus.REFUNDED)
            return
        if order.status in (
            OrderStatus.PENDING,
            OrderStatus.EXPIRED,
            OrderStatus.MANUAL_REVIEW,
        ):
            self._record_payment_details(order, event.net_amount, event.payment_method)
            order.payment_failure_reason = event.failure_reason or (
                status.failure_reason if status is not None else None
            )
            await self._order_repository.commit()
            logger.info(
                "payment_failed_attempt",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )

    async def _process_refund(
        self,
        order: Order,
        provider: PaymentProvider,
        event: WebhookEvent,
    ) -> None:
        if order.status is OrderStatus.REFUNDED:
            return
        verified = False
        if event.transaction_reference:
            try:
                transaction = await provider.get_transaction(event.transaction_reference)
            except NotFoundError:
                verified = True
            except Exception:
                verified = True
            else:
                if transaction is None or transaction.status is ProviderPaymentStatus.REFUNDED:
                    verified = True
        else:
            verified = True
        if not verified:
            return
        if OrderStatus.REFUNDED not in ALLOWED_TRANSITIONS[order.status]:
            return
        await self._apply_status(order, OrderStatus.REFUNDED)

    async def _reconcile_order(self, order: Order, *, final: bool) -> bool:
        provider = self._payment_registry.get(order.provider)
        if provider is None:
            return False
        if not order.provider_reference:
            if final and OrderStatus.FAILED in ALLOWED_TRANSITIONS[order.status]:
                return await self._apply_status(order, OrderStatus.FAILED)
            return False
        try:
            status = await provider.get_status(order.provider_reference)
        except NotFoundError:
            if final:
                return await self._apply_status(order, OrderStatus.FAILED)
            if provider.expires_order_at_ttl:
                return False
            return await self._apply_status(order, OrderStatus.EXPIRED)
        except Exception:
            logger.warning(
                "order_status_check_failed",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
            return False

        if status.status is ProviderPaymentStatus.SUCCEEDED:
            if OrderStatus.PAID not in ALLOWED_TRANSITIONS[order.status]:
                return False
            self._record_payment_details(order, status.net_amount, status.payment_method)
            if status.amount is None or status.amount < order.amount:
                await self._mark_manual_review(order, status.amount)
                return True
            return await self._apply_status(order, OrderStatus.PAID)
        if status.status is ProviderPaymentStatus.REFUNDED:
            if OrderStatus.REFUNDED not in ALLOWED_TRANSITIONS[order.status]:
                return False
            return await self._apply_status(order, OrderStatus.REFUNDED)
        if final:
            if OrderStatus.FAILED not in ALLOWED_TRANSITIONS[order.status]:
                return False
            return await self._apply_status(order, OrderStatus.FAILED)
        if status.expired or status.status is ProviderPaymentStatus.CANCELLED:
            if OrderStatus.EXPIRED not in ALLOWED_TRANSITIONS[order.status]:
                return False
            return await self._apply_status(order, OrderStatus.EXPIRED)
        if status.status is ProviderPaymentStatus.FAILED:
            order.payment_failure_reason = status.failure_reason
            await self._order_repository.commit()
        return False

    async def _mark_manual_review(self, order: Order, paid_amount: int | None) -> None:
        if order.status is OrderStatus.MANUAL_REVIEW:
            return
        if OrderStatus.MANUAL_REVIEW not in ALLOWED_TRANSITIONS[order.status]:
            return
        order.payment_failure_reason = "amount_mismatch"
        await self._apply_status(order, OrderStatus.MANUAL_REVIEW)
        await self._admin_repository.add_audit_log(
            None,
            AdminAuditAction.PAYMENT_MANUAL_REVIEW,
            order.id,
            None,
            new_value={
                "paid_amount": paid_amount,
                "expected_amount": order.amount,
            },
        )
        await self._order_repository.commit()
        logger.warning(
            "payment_amount_mismatch_manual_review",
            extra={"extra_fields": {"order_id": str(order.id)}},
        )

    async def _apply_status(self, order: Order, target: OrderStatus) -> bool:
        if order.status is target:
            return False
        if target not in ALLOWED_TRANSITIONS[order.status]:
            raise ConflictError("Transition de statut de commande invalide.")

        order.status = target
        if target is OrderStatus.PAID:
            order.paid_at = datetime.now(UTC)
            order.payment_failure_reason = None
        await self._order_repository.commit()

        if target in (OrderStatus.PAID, OrderStatus.REFUNDED):
            await self._cache_repository.invalidate_counters(order.ebook_id)
            await self._cache_repository.bump_version()

        if target is OrderStatus.REFUNDED:
            await self._order_repository.revoke_download_tokens(order.id)
            await self._order_repository.commit()

        if target is OrderStatus.PAID:
            await self._task_queue.enqueue_fulfill_order(order.id)
            logger.info(
                "order_paid",
                extra={
                    "extra_fields": {
                        "order_id": str(order.id),
                        "provider": order.provider,
                        "amount": order.amount,
                        "email": mask_email(order.buyer_email),
                    }
                },
            )
        elif target is OrderStatus.FAILED:
            logger.info(
                "order_failed",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
        elif target is OrderStatus.EXPIRED:
            logger.info(
                "order_expired",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
        elif target is OrderStatus.MANUAL_REVIEW:
            logger.info(
                "order_manual_review",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
        elif target is OrderStatus.REFUNDED:
            logger.info(
                "order_refunded",
                extra={"extra_fields": {"order_id": str(order.id)}},
            )
        return True

    def _record_payment_details(
        self,
        order: Order,
        net_amount: int | None,
        payment_method: str | None,
    ) -> None:
        if net_amount is not None:
            order.net_amount = net_amount
        if payment_method:
            order.payment_method_used = payment_method[:50]

    def _normalize_idempotency_key(self, idempotency_key: str | None) -> str | None:
        if idempotency_key is None:
            return None
        key = idempotency_key.strip()
        if not key:
            raise BadRequestError("Clé d'idempotence invalide.")
        if len(key) > 255:
            raise BadRequestError("Clé d'idempotence invalide.")
        return key

    async def _parse_webhook_body(self, request: Request) -> dict[str, Any]:
        body = await request.body()
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError) as error:
            raise BadRequestError("Payload de webhook invalide.") from error
        if not isinstance(payload, dict):
            raise BadRequestError("Payload de webhook invalide.")
        return payload

    def _apply_initiation(self, order: Order, initiation: PaymentInitiation) -> None:
        order.provider_reference = initiation.provider_reference
        order.payment_url = initiation.redirect_url
        order.payment_expires_at = initiation.expires_at
        order.payment_failure_reason = None

    def _create_response(
        self,
        order: Order,
        coupon_code: str | None = None,
        claim_token: str | None = None,
    ) -> OrderCreateResponse:
        return OrderCreateResponse(
            public_id=order.id,
            status=order.status,
            amount=order.amount,
            original_amount=order.original_amount or 0,
            discount_amount=order.discount_amount or 0,
            coupon_code=coupon_code,
            currency=order.currency,
            provider=order.provider,
            payment_url=order.payment_url,
            payment_expires_at=order.payment_expires_at,
            created_at=order.created_at,
            claim_token=claim_token,
        )

    def _duplicate_free_response(
        self,
        order: Order,
        *,
        original_amount: int,
        discount_amount: int,
        coupon_code: str | None,
        now: datetime,
    ) -> OrderCreateResponse:
        return OrderCreateResponse(
            public_id=None,
            status=OrderStatus.PAID,
            amount=0,
            original_amount=original_amount,
            discount_amount=discount_amount,
            coupon_code=coupon_code,
            currency=order.currency,
            provider="free",
            payment_url=None,
            payment_expires_at=None,
            created_at=now,
            delivery_email=order.buyer_email,
        )

    def _status_response(self, order: Order) -> OrderStatusResponse:
        return OrderStatusResponse(
            public_id=order.id,
            status=order.status,
            amount=order.amount,
            original_amount=order.original_amount or 0,
            discount_amount=order.discount_amount or 0,
            currency=order.currency,
            provider=order.provider,
            payment_url=order.payment_url if order.status is OrderStatus.PENDING else None,
            payment_expires_at=order.payment_expires_at,
            created_at=order.created_at,
            paid_at=order.paid_at,
            fulfillment_status=order.fulfillment_status or FulfillmentStatus.PENDING,
        )

    def _admin_read(self, row: OrderAdminRow) -> AdminOrderRead:
        order = row.order
        return AdminOrderRead(
            id=order.id,
            buyer_name=order.buyer_name,
            buyer_email=order.buyer_email,
            ebook_id=order.ebook_id,
            ebook_title=row.ebook_title,
            ebook_slug=row.ebook_slug,
            amount=order.amount,
            original_amount=order.original_amount or 0,
            discount_amount=order.discount_amount or 0,
            coupon_code=row.coupon_code,
            currency=order.currency,
            status=order.status,
            provider=order.provider,
            provider_reference=order.provider_reference,
            payment_url=order.payment_url,
            payment_expires_at=order.payment_expires_at,
            payment_failure_reason=order.payment_failure_reason,
            payment_method_used=order.payment_method_used,
            net_amount=order.net_amount,
            paid_at=order.paid_at,
            created_at=order.created_at,
            fulfillment_status=order.fulfillment_status or FulfillmentStatus.PENDING,
        )
