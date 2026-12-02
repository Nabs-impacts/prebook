import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import { fetchOrderStatus, resendDownloadLink } from "../api/endpoints";
import { formatDateTime, formatPrice } from "../lib/format";
import type { OrderCreateResponse, OrderStatus, OrderStatusResponse } from "../types/api";

interface OrderLocationState {
  order?: OrderCreateResponse;
  buyerEmail?: string;
  ebookTitle?: string;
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
      public_id: routeState.order.public_id,
      status: routeState.order.status,
      amount: routeState.order.amount,
      currency: routeState.order.currency,
      payment_url: routeState.order.payment_url,
      payment_expires_at: routeState.order.payment_expires_at,
      created_at: routeState.order.created_at,
      paid_at: null,
    };
  });
  const [loading, setLoading] = useState(!routeState?.order);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [resendEmail, setResendEmail] = useState(() => {
    if (routeState?.buyerEmail) {
      return routeState.buyerEmail;
    }
    if (publicId) {
      const saved = sessionStorage.getItem(`prebook_order_${publicId}`);
      if (saved) {
        try {
          const parsed = JSON.parse(saved) as { email?: string };
          return parsed.email ?? "";
        } catch {
          return "";
        }
      }
    }
    return "";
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

  useEffect(() => {
    const controller = new AbortController();
    void loadStatus(Boolean(order), controller.signal);
    return () => controller.abort();
  }, [loadStatus]);

  useEffect(() => {
    if (!order || order.status !== "pending") {
      return;
    }
    const timer = window.setInterval(() => {
      void loadStatus(true);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [order, loadStatus]);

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
        <Link to="/" className="btn btn-secondary">
          Retour à l'accueil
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
          style={{ justifyContent: "space-between", marginBottom: 16 }}
        >
          <h1 className="title-xl" style={{ margin: 0 }}>
            Suivi de commande
          </h1>
          <span className={`badge badge-${order.status}`}>
            {STATUS_LABELS[order.status]}
          </span>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <p className="muted" style={{ marginTop: 0 }}>
          Référence commande : <code>{order.public_id}</code>
        </p>
        <p>
          Montant : <strong>{formatPrice(order.amount, order.currency)}</strong>
        </p>
        <p className="muted">
          Créée le {formatDateTime(order.created_at)}
          {order.paid_at ? ` · Payée le ${formatDateTime(order.paid_at)}` : ""}
        </p>

        {order.status === "pending" && (
          <div style={{ marginTop: 20 }}>
            <div className="alert alert-warn">
              Votre commande est en attente de règlement. Cette page se met à
              jour automatiquement dès confirmation du paiement.
              {order.payment_expires_at && (
                <>
                  {" "}
                  Lien valable jusqu'au{" "}
                  {formatDateTime(order.payment_expires_at)}.
                </>
              )}
            </div>
            <div className="actions-row">
              {order.payment_url && (
                <a
                  href={order.payment_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-primary"
                  style={{ width: "auto" }}
                >
                  Procéder au paiement
                </a>
              )}
              <button
                type="button"
                className="btn btn-secondary"
                disabled={refreshing}
                onClick={() => void loadStatus(false)}
              >
                {refreshing ? "Vérification..." : "Actualiser le statut"}
              </button>
            </div>
          </div>
        )}

        {order.status === "paid" && (
          <div style={{ marginTop: 20 }}>
            <div className="alert alert-success">
              Paiement reçu ! Votre PDF personnalisé est en cours de préparation
              et le lien de téléchargement est envoyé par email.
            </div>

            <h2 style={{ fontSize: "1.1rem", marginTop: 20 }}>
              Renvoyer le lien de téléchargement
            </h2>
            {resendError && (
              <div className="alert alert-error">{resendError}</div>
            )}
            {resendMessage && (
              <div className="alert alert-success">{resendMessage}</div>
            )}
            <form onSubmit={handleResend}>
              <div className="field">
                <label htmlFor="resend-email">Email utilisé lors de l'achat</label>
                <input
                  id="resend-email"
                  className="input"
                  type="email"
                  required
                  value={resendEmail}
                  onChange={(e) => setResendEmail(e.target.value)}
                  placeholder="vous@exemple.com"
                />
              </div>
              <button
                type="submit"
                className="btn btn-secondary"
                disabled={resendSending}
              >
                {resendSending ? "Envoi..." : "Renvoyer le lien par email"}
              </button>
            </form>
          </div>
        )}

        {order.status === "manual_review" && (
          <div className="alert alert-warn" style={{ marginTop: 20 }}>
            Votre paiement nécessite une vérification manuelle. Vous recevrez
            votre lien dès validation.
          </div>
        )}

        {(order.status === "expired" ||
          order.status === "failed" ||
          order.status === "refunded") && (
          <div style={{ marginTop: 20 }}>
            <div className="alert alert-error">
              {order.status === "expired" &&
                "Le délai de paiement a expiré. Vous pouvez créer une nouvelle commande."}
              {order.status === "failed" &&
                "Le paiement n'a pas abouti. Vous pouvez réessayer avec une nouvelle commande."}
              {order.status === "refunded" &&
                "Cette commande a été remboursée et les téléchargements ont été révoqués."}
            </div>
            <Link to="/" className="btn btn-secondary">
              Retourner à la page de vente
            </Link>
          </div>
        )}
      </section>
    </div>
  );
}
