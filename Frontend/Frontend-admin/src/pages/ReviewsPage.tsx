import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../api/client";
import {
  approveAdminReview,
  deleteAdminReview,
  fetchAdminReviews,
} from "../api/endpoints";
import { formatDateTime } from "../lib/format";
import type { AdminReviewListResponse, ReviewStatusFilter } from "../types/api";

export function ReviewsPage() {
  const [statusFilter, setStatusFilter] =
    useState<ReviewStatusFilter>("pending");
  const [page, setPage] = useState(1);
  const [reviews, setReviews] = useState<AdminReviewListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadReviews = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchAdminReviews(statusFilter, page, 20, signal);
        setReviews(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les avis.",
        );
      } finally {
        setLoading(false);
      }
    },
    [statusFilter, page],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadReviews(controller.signal);
    return () => controller.abort();
  }, [loadReviews]);

  async function handleApprove(reviewId: string) {
    setError(null);
    setNotice(null);
    try {
      await approveAdminReview(reviewId);
      setNotice("Avis approuvé.");
      await loadReviews();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Action impossible.");
    }
  }

  async function handleDelete(reviewId: string) {
    if (!window.confirm("Supprimer cet avis ?")) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await deleteAdminReview(reviewId);
      setNotice("Avis supprimé.");
      await loadReviews();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Suppression impossible.",
      );
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <h1 className="page-title">Modération des avis</h1>
        <div className="row">
          <select
            className="select"
            style={{ width: "auto" }}
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value as ReviewStatusFilter);
              setPage(1);
            }}
          >
            <option value="pending">En attente</option>
            <option value="approved">Approuvés</option>
            <option value="all">Tous</option>
          </select>
          <button
            type="button"
            className="btn"
            onClick={() => void loadReviews()}
            disabled={loading}
          >
            Actualiser
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Auteur</th>
                <th>Ebook</th>
                <th>Note</th>
                <th>Commentaire</th>
                <th>Statut</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {reviews?.items.map((review) => (
                <tr key={review.id}>
                  <td>{review.author_name}</td>
                  <td>{review.ebook_title}</td>
                  <td>{review.rating} / 5</td>
                  <td>{review.comment ?? "—"}</td>
                  <td>
                    <span
                      className={`badge ${review.is_approved ? "badge-ok" : "badge-warn"}`}
                    >
                      {review.is_approved ? "Approuvé" : "En attente"}
                    </span>
                  </td>
                  <td>{formatDateTime(review.created_at)}</td>
                  <td>
                    <div className="row">
                      {!review.is_approved && (
                        <button
                          type="button"
                          className="btn btn-primary"
                          onClick={() => void handleApprove(review.id)}
                        >
                          Approuver
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={() => void handleDelete(review.id)}
                      >
                        Supprimer
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {reviews && reviews.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted">
                    Aucun avis dans cette catégorie.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {reviews && reviews.pages > 1 && (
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
              Page {reviews.page} / {reviews.pages}
            </span>
            <button
              type="button"
              className="btn"
              disabled={page >= reviews.pages}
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
