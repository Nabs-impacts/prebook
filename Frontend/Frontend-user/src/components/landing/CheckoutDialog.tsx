import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import { createPortal } from "react-dom";
import { ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { ApiError } from "../../api/client";
import { createOrder, validateCoupon } from "../../api/endpoints";
import type { LandingCheckout } from "../../content/landing";
import { formatPrice } from "../../lib/format";
import type {
  CouponValidationResponse,
  EbookDetail,
  OrderCreate,
} from "../../types/api";

interface CheckoutDialogProps {
  open: boolean;
  onClose: () => void;
  ebook: EbookDetail;
  content: LandingCheckout;
  paymentsEnabled: boolean;
  paymentsDisabledLabel: string;
  isFree?: boolean;
}

export function CheckoutDialog({
  open,
  onClose,
  ebook,
  content,
  paymentsEnabled,
  paymentsDisabledLabel,
  isFree = false,
}: CheckoutDialogProps) {
  const navigate = useNavigate();
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const nameInputRef = useRef<HTMLInputElement | null>(null);
  const idempotencyRef = useRef<{ signature: string; key: string } | null>(null);

  const [buyerName, setBuyerName] = useState("");
  const [buyerEmail, setBuyerEmail] = useState("");
  const [buyerPhone, setBuyerPhone] = useState("");
  const [couponInput, setCouponInput] = useState("");
  const [appliedCoupon, setAppliedCoupon] =
    useState<CouponValidationResponse | null>(null);
  const [couponChecking, setCouponChecking] = useState(false);
  const [couponError, setCouponError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [duplicateMessage, setDuplicateMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const timer = window.setTimeout(() => {
      nameInputRef.current?.focus();
    }, 30);
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = originalOverflow;
      window.clearTimeout(timer);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose]);

  const handleKeyDown = (event: ReactKeyboardEvent<HTMLDivElement>) => {
    if (event.key !== "Tab") {
      return;
    }
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    const focusable = Array.from(
      dialog.querySelectorAll<HTMLElement>(
        'button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])',
      ),
    );
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (!first || !last) {
      return;
    }
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  };

  const effectiveTotal = appliedCoupon ? appliedCoupon.total : ebook.price;
  const effectiveFree = isFree || effectiveTotal === 0;
  const currency = appliedCoupon?.currency ?? "XOF";

  async function handleApplyCoupon() {
    const code = couponInput.trim();
    if (!code) {
      setCouponError(content.promoError);
      return;
    }
    setCouponChecking(true);
    setCouponError(null);
    setDuplicateMessage(null);
    try {
      const result = await validateCoupon({
        ebook_slug: ebook.slug,
        code,
      });
      setAppliedCoupon(result);
      setCouponInput(result.code);
      idempotencyRef.current = null;
    } catch (err) {
      setAppliedCoupon(null);
      if (err instanceof ApiError) {
        setCouponError(err.message);
      } else {
        setCouponError(content.promoError);
      }
    } finally {
      setCouponChecking(false);
    }
  }

  function handleRemoveCoupon() {
    setAppliedCoupon(null);
    setCouponInput("");
    setCouponError(null);
    idempotencyRef.current = null;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setDuplicateMessage(null);

    if (!effectiveFree && !paymentsEnabled) {
      setError(paymentsDisabledLabel);
      return;
    }

    const trimmedName = buyerName.trim();
    const trimmedEmail = buyerEmail.trim();
    const trimmedPhone = buyerPhone.trim();
    if (!trimmedName || !trimmedEmail || (!effectiveFree && !trimmedPhone)) {
      setError(
        effectiveFree ? content.freeValidationError : content.validationError,
      );
      return;
    }

    if (!effectiveFree) {
      const compactPhone = trimmedPhone.replace(/[\s.\-()]+/g, "");
      let phoneDigits = compactPhone;
      if (compactPhone.startsWith("+227")) {
        phoneDigits = compactPhone.slice(4);
      } else if (compactPhone.startsWith("00227")) {
        phoneDigits = compactPhone.slice(5);
      } else if (compactPhone.startsWith("227") && compactPhone.length === 11) {
        phoneDigits = compactPhone.slice(3);
      }
      if (!/^\d{8}$/.test(phoneDigits)) {
        setError(content.phoneValidationError);
        return;
      }
    }

    const signature = `${ebook.slug}|${trimmedName}|${trimmedEmail.toLowerCase()}|${effectiveFree ? "" : trimmedPhone}|${appliedCoupon?.code ?? ""}`;
    if (!idempotencyRef.current || idempotencyRef.current.signature !== signature) {
      idempotencyRef.current = { signature, key: crypto.randomUUID() };
    }

    const payload: OrderCreate = {
      ebook_slug: ebook.slug,
      buyer_name: trimmedName,
      buyer_email: trimmedEmail,
      ...(effectiveFree ? {} : { buyer_phone: trimmedPhone }),
      ...(appliedCoupon ? { coupon_code: appliedCoupon.code } : {}),
    };

    setSubmitting(true);
    try {
      const created = await createOrder(payload, idempotencyRef.current.key);
      idempotencyRef.current = null;
      if (!created.public_id) {
        const email = created.delivery_email ?? trimmedEmail;
        setDuplicateMessage(
          content.freeDuplicateMessageTemplate.replace("{email}", email),
        );
        return;
      }
      sessionStorage.setItem(
        `ebook_order_${created.public_id}`,
        JSON.stringify({
          email: trimmedEmail,
          ebookTitle: ebook.title,
          ...(created.claim_token ? { claimToken: created.claim_token } : {}),
        }),
      );
      if (created.payment_url) {
        window.location.assign(created.payment_url);
        return;
      }
      navigate(`/orders/${created.public_id}`, {
        state: {
          order: created,
          buyerEmail: trimmedEmail,
          ebookTitle: ebook.title,
        },
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(content.genericError);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) {
    return null;
  }

  const dialogTitle = effectiveFree ? content.freeTitle : content.title;
  const dialogDescription = effectiveFree
    ? content.freeDescription
    : content.description;
  const submitLabel = effectiveFree
    ? content.freeSubmitLabel
    : content.submitTemplate.replace(
        "{price}",
        formatPrice(effectiveTotal, currency),
      );
  const submittingLabel = effectiveFree
    ? content.freeSubmittingLabel
    : content.submittingLabel;
  const purchaseDisabled = submitting || (!effectiveFree && !paymentsEnabled);

  return createPortal(
    <div
      className="checkout-overlay"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        className="checkout-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="checkout-title"
        ref={dialogRef}
        onKeyDown={handleKeyDown}
      >
        <button
          type="button"
          className="checkout-close"
          aria-label={content.closeLabel}
          onClick={onClose}
        >
          ×
        </button>
        <h2 className="checkout-title" id="checkout-title">
          {dialogTitle}
        </h2>
        <p className="checkout-description">{dialogDescription}</p>

        {appliedCoupon ? (
          <div className="checkout-price-breakdown">
            <div className="checkout-price-line">
              <span>{content.promoOriginalLabel}</span>
              <span className="checkout-price-original">
                {formatPrice(appliedCoupon.original, currency)}
              </span>
            </div>
            <div className="checkout-price-line">
              <span>{content.promoDiscountLabel}</span>
              <span className="checkout-price-discount">
                -{formatPrice(appliedCoupon.discount, currency)}
              </span>
            </div>
            <div className="checkout-price-line checkout-price-total">
              <span>{content.promoTotalLabel}</span>
              <strong>
                {effectiveFree
                  ? content.freePriceLabel
                  : formatPrice(appliedCoupon.total, currency)}
              </strong>
            </div>
          </div>
        ) : (
          <p className="checkout-price">
            {isFree
              ? content.freePriceLabel
              : formatPrice(ebook.price)}
          </p>
        )}

        {!effectiveFree && !paymentsEnabled ? (
          <p className="checkout-alert">{paymentsDisabledLabel}</p>
        ) : null}
        {error ? <p className="checkout-alert">{error}</p> : null}
        {duplicateMessage ? (
          <p className="checkout-alert checkout-alert-success">
            {duplicateMessage}
          </p>
        ) : null}

        <form className="checkout-form" onSubmit={handleSubmit}>
          <div className="checkout-field">
            <label htmlFor="checkout-name">{content.nameLabel}</label>
            <input
              id="checkout-name"
              type="text"
              required
              maxLength={255}
              autoComplete="name"
              ref={nameInputRef}
              value={buyerName}
              onChange={(event) => setBuyerName(event.target.value)}
              placeholder={content.namePlaceholder}
            />
          </div>

          <div className="checkout-field">
            <label htmlFor="checkout-email">{content.emailLabel}</label>
            <input
              id="checkout-email"
              type="email"
              required
              autoComplete="email"
              value={buyerEmail}
              onChange={(event) => setBuyerEmail(event.target.value)}
              placeholder={content.emailPlaceholder}
            />
          </div>

          {!isFree ? (
            <div className="checkout-promo">
              <label className="checkout-promo-label" htmlFor="checkout-promo-code">
                {content.promoLabel}
              </label>
              {appliedCoupon ? (
                <div className="checkout-promo-applied">
                  <span>
                    {content.promoAppliedLabel}{" "}
                    <code>{appliedCoupon.code}</code>
                  </span>
                  <button
                    type="button"
                    className="checkout-promo-remove"
                    onClick={handleRemoveCoupon}
                  >
                    {content.promoRemoveLabel}
                  </button>
                </div>
              ) : (
                <div className="checkout-promo-row">
                  <input
                    id="checkout-promo-code"
                    type="text"
                    maxLength={64}
                    autoComplete="off"
                    value={couponInput}
                    onChange={(event) => setCouponInput(event.target.value)}
                    placeholder={content.promoPlaceholder}
                  />
                  <button
                    type="button"
                    className="checkout-promo-apply"
                    disabled={couponChecking}
                    onClick={() => void handleApplyCoupon()}
                  >
                    {couponChecking
                      ? content.promoApplyingLabel
                      : content.promoApplyLabel}
                  </button>
                </div>
              )}
              {couponError ? (
                <p className="checkout-promo-error">{couponError}</p>
              ) : null}
            </div>
          ) : null}

          {!effectiveFree ? (
            <div className="checkout-field">
              <label htmlFor="checkout-phone">{content.phoneLabel}</label>
              <input
                id="checkout-phone"
                type="tel"
                required
                inputMode="tel"
                maxLength={24}
                autoComplete="tel"
                value={buyerPhone}
                onChange={(event) => setBuyerPhone(event.target.value)}
                placeholder={content.phonePlaceholder}
              />
            </div>
          ) : null}

          <button
            type="submit"
            className="buy-button buy-button-checkout"
            disabled={purchaseDisabled}
          >
            <span>{submitting ? submittingLabel : submitLabel}</span>
            <span aria-hidden="true" className="buy-button-arrow">
              <ArrowRight size={18} />
            </span>
          </button>
        </form>

        <p className="checkout-note">
          {effectiveFree ? content.freeSecureNote : content.secureNote}
        </p>
      </div>
    </div>,
    document.body,
  );
}
