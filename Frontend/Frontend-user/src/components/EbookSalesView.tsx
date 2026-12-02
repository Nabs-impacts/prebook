import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, resolveAssetUrl } from "../api/client";
import {
  createEbookReview,
  createOrder,
  fetchEbookReviews,
} from "../api/endpoints";
import { useSiteSettings } from "../context/SettingsContext";
import { formatDateTime, formatDuration, formatPrice } from "../lib/format";
import type { EbookDetail, ReviewListResponse } from "../types/api";

interface EbookSalesViewProps {
  ebook: EbookDetail;
}

export function EbookSalesView({ ebook }: EbookSalesViewProps) {
  const settings = useSiteSettings();
  const navigate = useNavigate();

  const [buyerName, setBuyerName] = useState("");
  const [buyerEmail, setBuyerEmail] = useState("");
  const [orderSubmitting, setOrderSubmitting] = useState(false);
  const [orderError, setOrderError] = useState<string | null>(null);
  const idempotencyRef = useRef<{ signature: string; key: string } | null>(null);

  const [reviewsPage, setReviewsPage] = useState(1);
  const [reviews, setReviews] = useState<ReviewListResponse | null>(null);
  const [reviewsLoading, setReviewsLoading] = useState(false);

  const [authorName, setAuthorName] = useState("");
  const [rating, setRating] = useState<number>(5);
  const [comment, setComment] = useState("");
  const [reviewSubmitting, setReviewSubmitting] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [reviewSuccess, setReviewSuccess] = useState<string | null>(null);

  const loadReviews = useCallback(
    async (page: number, signal?: AbortSignal) => {
      setReviewsLoading(true);
      try {
        const data = await fetchEbookReviews(ebook.slug, page, 10, signal);
        setReviews(data);
      } catch {
        setReviews(null);
      } finally {
        setReviewsLoading(false);
      }
    },
    [ebook.slug],
  );

  useEffect(() => {
    setReviewsPage(1);
  }, [ebook.slug]);

  useEffect(() => {
    const controller = new AbortController();
    void loadReviews(reviewsPage, controller.signal);
    return () => controller.abort();
  }, [loadReviews, reviewsPage]);

  const checkoutSignature = useMemo(
    () => `${ebook.slug}|${buyerName.trim()}|${buyerEmail.trim().toLowerCase()}`,
    [ebook.slug, buyerName, buyerEmail],
  );

  async function handleOrderSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOrderError(null);

    if (!settings.payments_enabled) {
      setOrderError("Les paiements sont temporairement désactivés.");
      return;
    }

    const trimmedName = buyerName.trim();
    const trimmedEmail = buyerEmail.trim();
    if (!trimmedName || !trimmedEmail) {
      setOrderError("Veuillez renseigner votre nom et votre email.");
      return;
    }

    if (
      !idempotencyRef.current ||
      idempotencyRef.current.signature !== checkoutSignature
    ) {
      idempotencyRef.current = {
        signature: checkoutSignature,
        key: crypto.randomUUID(),
      };
    }

    setOrderSubmitting(true);
    try {
      const created = await createOrder(
        {
          ebook_slug: ebook.slug,
          buyer_name: trimmedName,
          buyer_email: trimmedEmail,
        },
        idempotencyRef.current.key,
      );
      idempotencyRef.current = null;
      sessionStorage.setItem(
        `prebook_order_${created.public_id}`,
        JSON.stringify({
          email: trimmedEmail,
          ebookTitle: ebook.title,
        }),
      );
      navigate(`/orders/${created.public_id}`, {
        state: {
          order: created,
          buyerEmail: trimmedEmail,
          ebookTitle: ebook.title,
        },
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setOrderError(err.message);
      } else {
        setOrderError("Impossible de créer la commande pour le moment.");
      }
    } finally {
      setOrderSubmitting(false);
    }
  }

  async function handleReviewSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setReviewError(null);
    setReviewSuccess(null);

    const trimmedAuthor = authorName.trim();
    const trimmedComment = comment.trim();
    if (!trimmedAuthor) {
      setReviewError("Votre nom est requis.");
      return;
    }

    setReviewSubmitting(true);
    try {
      await createEbookReview(ebook.slug, {
        author_name: trimmedAuthor,
        rating,
        comment: trimmedComment.length > 0 ? trimmedComment : null,
      });
      setAuthorName("");
      setRating(5);
      setComment("");
      setReviewSuccess(
        "Merci, votre avis a été envoyé et sera affiché après validation.",
      );
    } catch (err) {
      if (err instanceof ApiError) {
        setReviewError(err.message);
      } else {
        setReviewError("Impossible d'envoyer votre avis.");
      }
    } finally {
      setReviewSubmitting(false);
    }
  }

  return (
    <div className="section-stack">
      <section className="sales-grid">
        <div className="card">
          <img
            src={resolveAssetUrl(ebook.cover_url)}
            alt={ebook.title}
            className="cover-frame"
          />
          <div style={{ marginTop: 20 }}>
            <h1 className="title-xl">{ebook.title}</h1>
            <p className="summary">{ebook.summary}</p>
            <div className="meta-row">
              {ebook.average_rating !== null && (
                <span className="meta-pill">
                  Note : {ebook.average_rating.toFixed(1)} / 5
                </span>
              )}
              {ebook.reviews_count !== null && settings.show_reviews_count && (
                <span className="meta-pill">
                  {ebook.reviews_count} avis
                </span>
              )}
              {ebook.purchases_count !== null &&
                settings.show_purchases_count && (
                  <span className="meta-pill">
                    {ebook.purchases_count} achats
                  </span>
                )}
            </div>
            <div className="description">{ebook.description}</div>
          </div>

          {ebook.video && (
            <div className="video-wrapper">
              <h2>Aperçu vidéo</h2>
              {ebook.video.provider === "external_url" &&
              ebook.video.embed_url ? (
                <iframe
                  className="video-frame"
                  src={ebook.video.embed_url}
                  title={`Aperçu de ${ebook.title}`}
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                />
              ) : ebook.video.hls_url ? (
                <video
                  className="video-frame"
                  controls
                  poster={ebook.video.thumbnail_url ?? undefined}
                  src={ebook.video.hls_url}
                />
              ) : null}
              {ebook.video.duration_seconds !== null && (
                <p className="muted">
                  Durée : {formatDuration(ebook.video.duration_seconds)}
                </p>
              )}
            </div>
          )}
        </div>

        <aside className="card">
          <p className="muted" style={{ marginTop: 0, marginBottom: 4 }}>
            Ebook PDF personnalisé
          </p>
          <p className="price-tag">{formatPrice(ebook.price)}</p>

          {!settings.payments_enabled && (
            <div className="alert alert-warn">
              Les paiements sont temporairement désactivés.
            </div>
          )}

          {orderError && <div className="alert alert-error">{orderError}</div>}

          <form onSubmit={handleOrderSubmit}>
            <div className="field">
              <label htmlFor="buyer-name">Nom complet</label>
              <input
                id="buyer-name"
                className="input"
                type="text"
                required
                maxLength={255}
                value={buyerName}
                onChange={(e) => setBuyerName(e.target.value)}
                placeholder="Ex. Aminata Diallo"
              />
            </div>

            <div className="field">
              <label htmlFor="buyer-email">Adresse email</label>
              <input
                id="buyer-email"
                className="input"
                type="email"
                required
                value={buyerEmail}
                onChange={(e) => setBuyerEmail(e.target.value)}
                placeholder="vous@exemple.com"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={orderSubmitting || !settings.payments_enabled}
            >
              {orderSubmitting
                ? "Création de la commande..."
                : `Acheter (${formatPrice(ebook.price)})`}
            </button>
          </form>

          <p className="muted" style={{ marginBottom: 0, marginTop: 12 }}>
            Après paiement, votre PDF unique vous est envoyé par email avec un
            lien de téléchargement sécurisé.
          </p>
        </aside>
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Avis des lecteurs</h2>
        {reviewsLoading && !reviews ? (
          <p className="muted">Chargement des avis...</p>
        ) : reviews && reviews.items.length > 0 ? (
          <>
            <div>
              {reviews.items.map((review) => (
                <article key={review.id} className="review-item">
                  <div className="actions-row" style={{ justifyContent: "space-between" }}>
                    <strong>{review.author_name}</strong>
                    <span className="muted">
                      {review.rating}/5 · {formatDateTime(review.created_at)}
                    </span>
                  </div>
                  {review.comment && (
                    <p style={{ margin: "6px 0 0" }}>{review.comment}</p>
                  )}
                </article>
              ))}
            </div>
            {reviews.pages > 1 && (
              <div className="pagination">
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={reviewsPage <= 1}
                  onClick={() => setReviewsPage((p) => Math.max(1, p - 1))}
                >
                  Précédent
                </button>
                <span className="muted">
                  Page {reviews.page} / {reviews.pages}
                </span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={reviewsPage >= reviews.pages}
                  onClick={() => setReviewsPage((p) => p + 1)}
                >
                  Suivant
                </button>
              </div>
            )}
          </>
        ) : (
          <p className="muted">Aucun avis publié pour le moment.</p>
        )}

        <hr
          style={{
            border: "none",
            borderTop: "1px solid var(--border)",
            margin: "24px 0",
          }}
        />

        <h3 style={{ marginTop: 0 }}>Laisser un avis</h3>
        {reviewError && <div className="alert alert-error">{reviewError}</div>}
        {reviewSuccess && (
          <div className="alert alert-success">{reviewSuccess}</div>
        )}

        <form onSubmit={handleReviewSubmit}>
          <div className="field">
            <label htmlFor="review-author">Votre nom</label>
            <input
              id="review-author"
              className="input"
              type="text"
              required
              maxLength={255}
              value={authorName}
              onChange={(e) => setAuthorName(e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="review-rating">Note</label>
            <select
              id="review-rating"
              className="select"
              value={rating}
              onChange={(e) => setRating(Number(e.target.value))}
            >
              <option value={5}>5 / 5</option>
              <option value={4}>4 / 5</option>
              <option value={3}>3 / 5</option>
              <option value={2}>2 / 5</option>
              <option value={1}>1 / 5</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="review-comment">Commentaire (optionnel)</label>
            <textarea
              id="review-comment"
              className="textarea"
              rows={3}
              maxLength={2000}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
            />
          </div>

          <button
            type="submit"
            className="btn btn-secondary"
            disabled={reviewSubmitting}
          >
            {reviewSubmitting ? "Envoi..." : "Envoyer mon avis"}
          </button>
        </form>
      </section>
    </div>
  );
}
