import { ArrowRight } from "lucide-react";
import { EmailInput } from "../components/EmailInput";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import {
  claimOrderDownload,
  fetchOrderStatus,
  resendDownloadLink,
} from "../api/endpoints";
import { provisionalLandingContent } from "../content/landing";
import { formatDateTime, formatPrice } from "../lib/format";
import type {
  OrderCreateResponse,
  OrderStatus,
  OrderStatusResponse,
} from "../types/api";

interface OrderLocationState {
  order?: OrderCreateResponse;
  buyerEmail?: string;
  ebookTitle?: string;
}

interface StoredOrderInfo {
  email?: string;
  ebookTitle?: string;
  claimToken?: string;
  claimed?: boolean;
}

const STATUS_LABELS: Record<OrderStatus, string> = {
  pending: "En attente de paiement",
  paid: "Paiement confirmé",
  failed: "Paiement échoué",
  refunded: "Remboursée",
  expired: "Lien expiré",
  manual_review: "Vérification manuelle",
};

export function OrderStatusPage() {
  const { publicId } = useParams<{ publicId: string }>();
  const location = useLocation();
  const routeState = (location.state as OrderLocationState | null) ?? null;

  const [order, setOrder] = useState<OrderStatusResponse | null>(() => {
    if (!routeState?.order) {
      return null;
    }
    return {
      public_id: routeState.order.public_id ?? "",
      status: routeState.order.status,
      amount: routeState.order.amount,
      original_amount: routeState.order.original_amount,
      discount_amount: routeState.order.discount_amount,
      currency: routeState.order.currency,
      provider: routeState.order.provider,
      payment_url: routeState.order.payment_url,
      payment_expires_at: routeState.order.payment_expires_at,
      created_at: routeState.order.created_at,
      paid_at: null,
      fulfillment_status: "pending",
    };
  });
  const [loading, setLoading] = useState(!routeState?.order);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const storedOrder = (() => {
    if (!publicId) {
      return null;
    }
    const saved = sessionStorage.getItem(`ebook_order_${publicId}`);
    if (!saved) {
      return null;
    }
    try {
      return JSON.parse(saved) as StoredOrderInfo;
    } catch {
      return null;
    }
  })();
  const claimToken = storedOrder?.claimToken ?? null;
  const [claimed, setClaimed] = useState(() => storedOrder?.claimed === true);
  const [claiming, setClaiming] = useState(false);
  const [claimError, setClaimError] = useState<string | null>(null);

  const [resendEmail, setResendEmail] = useState(() => {
    if (routeState?.buyerEmail) {
      return routeState.buyerEmail;
    }
    return storedOrder?.email ?? "";
  });
  const [resendSending, setResendSending] = useState(false);
  const [resendMessage, setResendMessage] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);

  const loadStatus = useCallback(
    async (silent = false, signal?: AbortSignal) => {
      if (!publicId) {
        setError("Identifiant de commande manquant.");
        setLoading(false);
        return;
      }
      if (!silent) {
        setRefreshing(true);
      }
      setError(null);
      try {
        const data = await fetchOrderStatus(publicId, signal);
        setOrder(data);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Impossible de vérifier le statut de la commande.");
        }
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [publicId],
  );

  const hasInitialOrder = Boolean(routeState?.order);

  useEffect(() => {
    const controller = new AbortController();
    void loadStatus(hasInitialOrder, controller.signal);
    return () => controller.abort();
  }, [hasInitialOrder, loadStatus]);

  useEffect(() => {
    const awaitingFulfillment =
      order?.status === "paid" &&
      order.fulfillment_status !== "done" &&
      Boolean(claimToken) &&
      !claimed;
    if (order?.status !== "pending" && !awaitingFulfillment) {
      return;
    }
    const timer = window.setInterval(() => {
      void loadStatus(true);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [order, claimToken, claimed, loadStatus]);

  function persistClaimState(nextClaimed: boolean) {
    setClaimed(nextClaimed);
    if (!publicId) {
      return;
    }
    const saved = sessionStorage.getItem(`ebook_order_${publicId}`);
    const current: StoredOrderInfo = saved
      ? (JSON.parse(saved) as StoredOrderInfo)
      : {};
    sessionStorage.setItem(
      `ebook_order_${publicId}`,
      JSON.stringify({ ...current, claimed: nextClaimed }),
    );
  }

  async function handleClaimDownload() {
    if (!publicId || !claimToken || claiming) {
      return;
    }
    setClaiming(true);
    setClaimError(null);
    try {
      const response = await claimOrderDownload(publicId, claimToken);
      persistClaimState(true);
      window.location.assign(response.download_url);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        persistClaimState(true);
      } else if (err instanceof ApiError) {
        setClaimError(err.message);
      } else {
        setClaimError("Impossible de préparer le téléchargement.");
      }
    } finally {
      setClaiming(false);
    }
  }

  async function handleResend(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!publicId) {
      return;
    }
    setResendError(null);
    setResendMessage(null);
    setResendSending(true);
    try {
      const response = await resendDownloadLink({
        order_public_id: publicId,
        email: resendEmail.trim(),
      });
      setResendMessage(response.message);
    } catch (err) {
      if (err instanceof ApiError) {
        setResendError(err.message);
      } else {
        setResendError("Impossible de renvoyer le lien pour le moment.");
      }
    } finally {
      setResendSending(false);
    }
  }

  if (loading) {
    return (
      <section className="card">
        <p className="muted" style={{ margin: 0 }}>
          Chargement de la commande...
        </p>
      </section>
    );
  }

  if (error && !order) {
    return (
      <section className="card">
        <div className="alert alert-error">{error}</div>
        <Link to="/" className="btn btn-outline">
          Retour à l’accueil
        </Link>
      </section>
    );
  }

  if (!order) {
    return null;
  }

  return (
    <div className="section-stack">
      <section className="card">
        <div
          className="actions-row"
          style={{ justifyContent: "space-between", marginBottom: 14 }}
        >
          <h1 className="title-xl" style={{ margin: 0 }}>
            Suivi de commande
          </h1>
          <span className={`badge badge-${order.status}`}>
            {order.status === "paid" && order.provider === "free"
              ? "Commande confirmée"
              : STATUS_LABELS[order.status]}
          </span>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <div className="order-meta-list">
          <div className="order-meta-row">
            <span className="order-meta-label">Référence</span>
            <code className="order-code">{order.public_id}</code>
          </div>
          {order.discount_amount > 0 ? (
            <>
              <div className="order-meta-row">
                <span className="order-meta-label">Prix initial</span>
                <span>{formatPrice(order.original_amount, order.currency)}</span>
              </div>
              <div className="order-meta-row">
                <span className="order-meta-label">Réduction</span>
                <span>
                  -{formatPrice(order.discount_amount, order.currency)}
                </span>
              </div>
            </>
          ) : null}
          <div className="order-meta-row">
            <span className="order-meta-label">Montant</span>
            <strong>
              {order.amount === 0
                ? provisionalLandingContent.checkout.freePriceLabel
                : formatPrice(order.amount, order.currency)}
            </strong>
          </div>
          <div className="order-meta-row">
            <span className="order-meta-label">Créée le</span>
            <span>{formatDateTime(order.created_at)}</span>
          </div>
          {order.paid_at ? (
            <div className="order-meta-row">
              <span className="order-meta-label">
                {order.provider === "free" ? "Confirmée le" : "Payée le"}
              </span>
              <span>{formatDateTime(order.paid_at)}</span>
            </div>
          ) : null}
        </div>

        {order.status === "pending" && (
          <div className="section-stack" style={{ gap: 12 }}>
            <div className="alert alert-warn" style={{ marginBottom: 0 }}>
              Ta commande est en attente de règlement. Cette page se met à jour
              automatiquement dès confirmation du paiement.
              {order.payment_expires_at ? (
                <>
                  {" "}
                  Lien valable jusqu’au{" "}
                  {formatDateTime(order.payment_expires_at)}.
                </>
              ) : null}
            </div>
            {order.payment_url ? (
              <a
                href={order.payment_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-primary"
              >
                Procéder au paiement
                <ArrowRight size={16} aria-hidden="true" />
              </a>
            ) : null}
            <button
              type="button"
              className="btn btn-outline"
              disabled={refreshing}
              onClick={() => void loadStatus(false)}
            >
              {refreshing ? "Vérification..." : "Actualiser le statut"}
            </button>
          </div>
        )}

        {order.status === "paid" && (
          <div className="divider-top">
            <div className="alert alert-success">
              {order.provider === "free"
                ? provisionalLandingContent.checkout.freeSuccessMessage
                : "Paiement reçu ! Ton PDF personnalisé est prêt et ton lien de téléchargement est envoyé par email."}
            </div>

            {claimToken &&
              (claimed ? (
                <p className="muted" style={{ margin: "0 0 16px" }}>
                  Déjà téléchargé, utilise le lien reçu par email.
                </p>
              ) : (
                <div style={{ marginBottom: 16 }}>
                  {claimError && (
                    <div className="alert alert-error">{claimError}</div>
                  )}
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={
                      claiming || order.fulfillment_status !== "done"
                    }
                    onClick={() => void handleClaimDownload()}
                  >
                    {order.fulfillment_status !== "done" || claiming
                      ? "Préparation..."
                      : "Télécharger mon guide"}
                  </button>
                </div>
              ))}

            <h2
              style={{
                fontSize: 18,
                fontWeight: 800,
                letterSpacing: "-0.02em",
                margin: "0 0 12px",
              }}
            >
              Renvoyer le lien par email
            </h2>
            {resendError && (
              <div className="alert alert-error">{resendError}</div>
            )}
            {resendMessage && (
              <div className="alert alert-success">{resendMessage}</div>
            )}
            <form onSubmit={handleResend}>
              <div className="field">
                <label htmlFor="resend-email">
                  {order.provider === "free"
                    ? "Email utilisé pour la commande"
                    : "Email utilisé lors de l’achat"}
                </label>
                <EmailInput
                  id="resend-email"
                  className="input"
                  required
                  value={resendEmail}
                  onValueChange={setResendEmail}
                  placeholder="toi@exemple.com"
                />
              </div>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={resendSending}
              >
                {resendSending ? "Envoi..." : "Renvoyer mon lien"}
                {!resendSending ? (
                  <ArrowRight size={16} aria-hidden="true" />
                ) : null}
              </button>
            </form>
          </div>
        )}

        {order.status === "manual_review" && (
          <div className="alert alert-warn" style={{ marginBottom: 0 }}>
            Ton paiement nécessite une vérification manuelle. Tu recevras ton
            lien dès validation.
          </div>
        )}

        {(order.status === "expired" ||
          order.status === "failed" ||
          order.status === "refunded") && (
          <div className="section-stack" style={{ gap: 12 }}>
            <div className="alert alert-error" style={{ marginBottom: 0 }}>
              {order.status === "expired" &&
                "Le délai de paiement a expiré. Tu peux créer une nouvelle commande."}
              {order.status === "failed" &&
                "Le paiement n’a pas abouti. Tu peux réessayer avec une nouvelle commande."}
              {order.status === "refunded" &&
                "Cette commande a été remboursée et les téléchargements ont été révoqués."}
            </div>
            <Link to="/" className="btn btn-primary">
              Retourner à la page de vente
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
        )}
      </section>
    </div>
  );
}
