import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  fetchAdminOrder,
  fetchAdminOrders,
  fetchOrderDownloads,
  recheckAdminOrder,
  refundAdminOrder,
  regenerateOrderDownload,
  resendAdminDelivery,
  revokeOrderDownloads,
  traceWatermark,
} from "../api/endpoints";
import { formatDateTime, formatPrice } from "../lib/format";
import type {
  AdminOrderDownloadsResponse,
  AdminOrderListResponse,
  AdminOrderRead,
  OrderStatus,
  WatermarkTraceResponse,
} from "../types/api";

export function OrdersPage() {
  const [statusFilter, setStatusFilter] = useState<OrderStatus | "">("");
  const [emailFilter, setEmailFilter] = useState("");
  const [slugFilter, setSlugFilter] = useState("");
  const [page, setPage] = useState(1);

  const [orders, setOrders] = useState<AdminOrderListResponse | null>(null);
  const [selectedOrder, setSelectedOrder] = useState<AdminOrderRead | null>(
    null,
  );
  const [downloads, setDownloads] =
    useState<AdminOrderDownloadsResponse | null>(null);

  const [traceResult, setTraceResult] = useState<WatermarkTraceResponse | null>(
    null,
  );
  const [tracing, setTracing] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadOrders = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchAdminOrders(
          {
            status: statusFilter,
            email: emailFilter.trim() || undefined,
            ebook_slug: slugFilter.trim() || undefined,
            page,
            page_size: 20,
          },
          signal,
        );
        setOrders(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les commandes.",
        );
      } finally {
        setLoading(false);
      }
    },
    [statusFilter, emailFilter, slugFilter, page],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadOrders(controller.signal);
    return () => controller.abort();
  }, [loadOrders]);

  function handleFilterSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    void loadOrders();
  }

  async function inspectOrder(orderId: string) {
    setError(null);
    setNotice(null);
    try {
      const [detail, dl] = await Promise.all([
        fetchAdminOrder(orderId),
        fetchOrderDownloads(orderId),
      ]);
      setSelectedOrder(detail);
      setDownloads(dl);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Chargement du détail impossible.",
      );
    }
  }

  async function handleRecheck(orderId: string) {
    setError(null);
    setNotice(null);
    try {
      const updated = await recheckAdminOrder(orderId);
      setSelectedOrder(updated);
      setNotice(`Commande revérifiée (${updated.status}).`);
      await loadOrders();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Vérification impossible.",
      );
    }
  }

  async function handleRefund(orderId: string) {
    if (!window.confirm("Rembourser cette commande et révoquer ses liens ?")) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      const updated = await refundAdminOrder(orderId);
      setSelectedOrder(updated);
      setNotice("Commande remboursée.");
      await loadOrders();
      const dl = await fetchOrderDownloads(orderId);
      setDownloads(dl);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Remboursement impossible.",
      );
    }
  }

  async function handleRegenerate(orderId: string) {
    setError(null);
    setNotice(null);
    try {
      const dl = await regenerateOrderDownload(orderId);
      setDownloads(dl);
      setNotice("Nouveau lien généré et envoyé par email.");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Régénération impossible.",
      );
    }
  }

  async function handleResendDelivery(orderId: string) {
    setError(null);
    setNotice(null);
    try {
      await resendAdminDelivery(orderId);
      setNotice("Livraison renvoyée par email.");
      const dl = await fetchOrderDownloads(orderId);
      setDownloads(dl);
      const detail = await fetchAdminOrder(orderId);
      setSelectedOrder(detail);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Renvoi de la livraison impossible.",
      );
    }
  }

  async function handleRevoke(orderId: string) {
    setError(null);
    setNotice(null);
    try {
      await revokeOrderDownloads(orderId);
      const dl = await fetchOrderDownloads(orderId);
      setDownloads(dl);
      setNotice("Tokens de téléchargement révoqués.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Révocation impossible.");
    }
  }

  async function handleTraceFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    setTracing(true);
    setError(null);
    setTraceResult(null);
    try {
      const res = await traceWatermark(file);
      setTraceResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Traçage impossible.");
    } finally {
      setTracing(false);
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <h1 className="page-title">Commandes & DRM</h1>
        <button
          type="button"
          className="btn"
          onClick={() => void loadOrders()}
          disabled={loading}
        >
          Actualiser
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Tracer un PDF tatoué</h2>
        <div className="row">
          <label className="btn btn-primary">
            {tracing ? "Analyse en cours..." : "Analyser un fichier PDF"}
            <input
              type="file"
              accept="application/pdf"
              hidden
              disabled={tracing}
              onChange={(e) => void handleTraceFile(e)}
            />
          </label>
        </div>
        {traceResult && (
          <div style={{ marginTop: 12 }}>
            {traceResult.found ? (
              <div className="alert alert-success">
                <strong>Tatouage identifié</strong> · ID :{" "}
                <code>{traceResult.watermark_id}</code> · Commande :{" "}
                <code>{traceResult.order_id}</code> · Acheteur :{" "}
                {traceResult.buyer_name} ({traceResult.buyer_email}) · Ebook :{" "}
                {traceResult.ebook_title} · Date :{" "}
                {formatDateTime(traceResult.ordered_at)}
              </div>
            ) : (
              <div className="alert alert-error">
                Aucun identifiant de tatouage Prebook trouvé dans ce fichier.
              </div>
            )}
          </div>
        )}
      </section>

      <section className="card">
        <form className="row" onSubmit={handleFilterSubmit}>
          <select
            className="select"
            style={{ width: "auto" }}
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value as OrderStatus | "");
              setPage(1);
            }}
          >
            <option value="">Tous les statuts</option>
            <option value="pending">En attente</option>
            <option value="paid">Payée</option>
            <option value="manual_review">Revue manuelle</option>
            <option value="expired">Expirée</option>
            <option value="failed">Échouée</option>
            <option value="refunded">Remboursée</option>
          </select>
          <input
            className="input"
            style={{ width: 220 }}
            type="text"
            placeholder="Email acheteur"
            value={emailFilter}
            onChange={(e) => setEmailFilter(e.target.value)}
          />
          <input
            className="input"
            style={{ width: 180 }}
            type="text"
            placeholder="Slug ebook"
            value={slugFilter}
            onChange={(e) => setSlugFilter(e.target.value)}
          />
          <button type="submit" className="btn btn-primary">
            Filtrer
          </button>
        </form>
      </section>

      {selectedOrder && (
        <section className="card">
          <div className="page-header" style={{ marginBottom: 12 }}>
            <div>
              <h2 style={{ margin: 0 }}>
                Commande <code>{selectedOrder.id}</code>
              </h2>
              <div className="muted">
                {selectedOrder.buyer_name} ({selectedOrder.buyer_email}) ·{" "}
                {selectedOrder.ebook_title}
              </div>
            </div>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setSelectedOrder(null);
                setDownloads(null);
              }}
            >
              Fermer
            </button>
          </div>

          <div className="row" style={{ marginBottom: 12 }}>
            <span className={`badge badge-${selectedOrder.status}`}>
              {selectedOrder.status}
            </span>
            <span className="muted">
              Livraison : {selectedOrder.fulfillment_status}
            </span>
            <span>
              Brut :{" "}
              <strong>
                {selectedOrder.amount === 0
                  ? "Gratuit"
                  : formatPrice(selectedOrder.amount, selectedOrder.currency)}
              </strong>
            </span>
            {selectedOrder.discount_amount > 0 && (
              <>
                <span className="muted">
                  Initial :{" "}
                  {formatPrice(
                    selectedOrder.original_amount,
                    selectedOrder.currency,
                  )}
                </span>
                <span className="muted">
                  Réduction : -
                  {formatPrice(
                    selectedOrder.discount_amount,
                    selectedOrder.currency,
                  )}
                </span>
                {selectedOrder.coupon_code && (
                  <span className="muted">
                    Coupon : <code>{selectedOrder.coupon_code}</code>
                  </span>
                )}
              </>
            )}
            {selectedOrder.net_amount !== null && (
              <span>
                Net :{" "}
                <strong>
                  {formatPrice(selectedOrder.net_amount, selectedOrder.currency)}
                </strong>
              </span>
            )}
            {selectedOrder.payment_method_used && (
              <span className="muted">
                Méthode : {selectedOrder.payment_method_used}
              </span>
            )}
            {selectedOrder.provider_reference && (
              <span className="muted">
                Réf provider : <code>{selectedOrder.provider_reference}</code>
              </span>
            )}
          </div>

          {selectedOrder.payment_failure_reason && (
            <div className="alert alert-error" style={{ marginBottom: 12 }}>
              Motif d'échec : {selectedOrder.payment_failure_reason}
            </div>
          )}

          <div className="row" style={{ marginBottom: 16 }}>
            <button
              type="button"
              className="btn"
              onClick={() => void handleRecheck(selectedOrder.id)}
            >
              Revérifier paiement
            </button>
            {selectedOrder.status !== "refunded" &&
              selectedOrder.status !== "failed" && (
                <button
                  type="button"
                  className="btn btn-danger"
                  onClick={() => void handleRefund(selectedOrder.id)}
                >
                  Rembourser
                </button>
              )}
            {selectedOrder.status === "paid" && (
              <>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void handleRegenerate(selectedOrder.id)}
                >
                  Régénérer le lien
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => void handleResendDelivery(selectedOrder.id)}
                >
                  Renvoyer
                </button>
              </>
            )}
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => void handleRevoke(selectedOrder.id)}
            >
              Révoquer les liens
            </button>
          </div>

          {downloads && (
            <div className="grid-2">
              <div>
                <h3 style={{ marginTop: 0 }}>Tokens ({downloads.tokens.length})</h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Téléchargements</th>
                        <th>Expire le</th>
                        <th>Révoqué</th>
                      </tr>
                    </thead>
                    <tbody>
                      {downloads.tokens.map((tok) => (
                        <tr key={tok.id}>
                          <td>
                            {tok.download_count} / {tok.max_downloads}
                          </td>
                          <td>{formatDateTime(tok.expires_at)}</td>
                          <td>{formatDateTime(tok.revoked_at)}</td>
                        </tr>
                      ))}
                      {downloads.tokens.length === 0 && (
                        <tr>
                          <td colSpan={3} className="muted">
                            Aucun token.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <div>
                <h3 style={{ marginTop: 0 }}>
                  Événements ({downloads.events.length})
                </h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>User-Agent</th>
                      </tr>
                    </thead>
                    <tbody>
                      {downloads.events.map((ev) => (
                        <tr key={ev.id}>
                          <td>{formatDateTime(ev.created_at)}</td>
                          <td className="muted">{ev.user_agent ?? "—"}</td>
                        </tr>
                      ))}
                      {downloads.events.length === 0 && (
                        <tr>
                          <td colSpan={2} className="muted">
                            Aucun téléchargement.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Acheteur</th>
                <th>Ebook</th>
                <th>Montant</th>
                <th>Coupon</th>
                <th>Statut</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {orders?.items.map((order) => (
                <tr key={order.id}>
                  <td>
                    <div>
                      <strong>{order.buyer_name}</strong>
                    </div>
                    <div className="muted">{order.buyer_email}</div>
                  </td>
                  <td>{order.ebook_title}</td>
                  <td>
                    {order.amount === 0
                      ? "Gratuit"
                      : formatPrice(order.amount, order.currency)}
                  </td>
                  <td>
                    {order.coupon_code ? (
                      <>
                        <code>{order.coupon_code}</code>
                        {order.discount_amount > 0 && (
                          <div className="muted">
                            -
                            {formatPrice(
                              order.discount_amount,
                              order.currency,
                            )}
                          </div>
                        )}
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td>
                    <span className={`badge badge-${order.status}`}>
                      {order.status}
                    </span>
                  </td>
                  <td>{formatDateTime(order.created_at)}</td>
                  <td>
                    <div className="row">
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void inspectOrder(order.id)}
                      >
                        Détails
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void handleRecheck(order.id)}
                      >
                        Recheck
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {orders && orders.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted">
                    Aucune commande trouvée.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {orders && orders.pages > 1 && (
          <div className="row" style={{ justifyContent: "space-between", marginTop: 12 }}>
            <button
              type="button"
              className="btn"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Précédent
            </button>
            <span className="muted">
              Page {orders.page} / {orders.pages}
            </span>
            <button
              type="button"
              className="btn"
              disabled={page >= orders.pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
