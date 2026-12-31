import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Star } from "lucide-react";
import { ApiError } from "../../api/client";
import { createEbookReview, fetchEbookReviews } from "../../api/endpoints";
import type { LandingSocialProof } from "../../content/landing";
import type { ReviewRead } from "../../types/api";
import { Highlight } from "./Highlight";
import { TestimonialCarousel } from "./TestimonialCarousel";

interface SocialProofSectionProps {
  socialProof: LandingSocialProof;
  purchasesCount: number | null;
  showPurchasesCount: boolean;
  ebookSlug?: string;
  showReviewsCount?: boolean;
}

export function SocialProofSection({
  socialProof,
  purchasesCount,
  showPurchasesCount,
  ebookSlug,
  showReviewsCount = false,
}: SocialProofSectionProps) {
  const showCount = showPurchasesCount && purchasesCount !== null;
  const formattedCount = showCount
    ? new Intl.NumberFormat("fr-FR").format(purchasesCount)
    : "";

  const [reviews, setReviews] = useState<ReviewRead[]>([]);
  const [reviewsPage, setReviewsPage] = useState(1);
  const [reviewsTotalPages, setReviewsTotalPages] = useState(1);
  const [reviewsLoadingMore, setReviewsLoadingMore] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [authorName, setAuthorName] = useState("");
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);

  const loadReviews = useCallback(
    async (page: number, append: boolean, signal?: AbortSignal) => {
      if (!ebookSlug) {
        return;
      }
      if (append) {
        setReviewsLoadingMore(true);
      }
      try {
        const data = await fetchEbookReviews(ebookSlug, page, 3, signal);
        setReviews((prev) => (append ? [...prev, ...data.items] : data.items));
        setReviewsPage(data.page);
        setReviewsTotalPages(data.pages);
      } catch {
        if (!append) {
          setReviews([]);
        }
      } finally {
        setReviewsLoadingMore(false);
      }
    },
    [ebookSlug],
  );

  useEffect(() => {
    if (!ebookSlug) {
      return;
    }
    const controller = new AbortController();
    void loadReviews(1, false, controller.signal);
    return () => controller.abort();
  }, [ebookSlug, loadReviews]);

  async function handleReviewSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!ebookSlug) {
      return;
    }
    const trimmedName = authorName.trim();
    if (!trimmedName) {
      setSubmitError("Veuillez renseigner votre nom.");
      return;
    }
    setSubmitError(null);
    setSubmitSuccess(null);
    setSubmitting(true);
    try {
      await createEbookReview(ebookSlug, {
        author_name: trimmedName,
        rating,
        comment: comment.trim() || null,
      });
      setAuthorName("");
      setRating(5);
      setComment("");
      setSubmitSuccess(
        "Merci pour ton avis ! Il apparaîtra dès qu’il sera validé.",
      );
      setFormOpen(false);
    } catch (err) {
      if (err instanceof ApiError) {
        setSubmitError(err.message);
      } else {
        setSubmitError("Impossible d’envoyer ton avis pour le moment.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section
      className="landing-section social-proof"
      aria-labelledby="social-title"
    >
      <h2 className="social-title" id="social-title">
        <Highlight>{socialProof.title}</Highlight>
      </h2>

      {showCount ? (
        <div className="social-count">
          <p className="social-count-number">{formattedCount}</p>
          <p className="social-count-caption">{socialProof.countCaption}</p>
        </div>
      ) : null}

      <TestimonialCarousel
        testimonials={socialProof.testimonials}
        previousLabel={socialProof.previousLabel}
        nextLabel={socialProof.nextLabel}
        slideLabelTemplate={socialProof.slideLabelTemplate}
        dotLabelTemplate={socialProof.dotLabelTemplate}
        regionLabel={socialProof.title}
      />

      {ebookSlug && (reviews.length > 0 || showReviewsCount) ? (
        <div className="reviews-wrap">
          {reviews.length > 0 ? (
            <div className="reviews-list">
              {reviews.map((review) => {
                const clampedRating = Math.max(1, Math.min(5, review.rating));
                return (
                <article className="rv" key={review.id}>
                  <p className="rv-text">
                    {review.comment || "Avis vérifié."}
                  </p>
                  <div className="rv-meta">
                    <span>{review.author_name}</span>
                    <span
                      className="rv-stars"
                      aria-label={`${clampedRating} sur 5`}
                    >
                      {Array.from({ length: 5 }, (_, starIndex) => (
                        <Star
                          key={starIndex}
                          size={13}
                          aria-hidden="true"
                          fill={
                            starIndex < clampedRating
                              ? "currentColor"
                              : "none"
                          }
                          className={
                            starIndex < clampedRating
                              ? "star-filled"
                              : "star-empty"
                          }
                        />
                      ))}
                    </span>
                  </div>
                </article>
                );
              })}
            </div>
          ) : null}

          {reviewsPage < reviewsTotalPages ? (
            <button
              type="button"
              className="more-btn"
              disabled={reviewsLoadingMore}
              onClick={() => void loadReviews(reviewsPage + 1, true)}
            >
              {reviewsLoadingMore ? "Chargement..." : "Voir plus d’avis"}
            </button>
          ) : null}

          <div className="review-toggle-row">
            <button
              type="button"
              className="review-toggle-link"
              onClick={() => {
                setFormOpen((prev) => !prev);
                setSubmitError(null);
              }}
            >
              {formOpen ? "Fermer le formulaire" : "Laisser un avis"}
            </button>
          </div>

          {submitSuccess ? (
            <div className="alert alert-success" style={{ marginTop: 12 }}>
              {submitSuccess}
            </div>
          ) : null}

          {formOpen ? (
            <form className="review-form-card" onSubmit={handleReviewSubmit}>
              {submitError ? (
                <div className="alert alert-error">{submitError}</div>
              ) : null}
              <div className="field">
                <label htmlFor="review-author">Ton prénom</label>
                <input
                  id="review-author"
                  className="input"
                  type="text"
                  required
                  maxLength={255}
                  value={authorName}
                  onChange={(event) => setAuthorName(event.target.value)}
                  placeholder="Ex. Kofi"
                />
              </div>
              <div className="field">
                <label htmlFor="review-rating">Note</label>
                <select
                  id="review-rating"
                  className="select"
                  value={rating}
                  onChange={(event) => setRating(Number(event.target.value))}
                >
                  <option value={5}>5 / 5 — Excellent</option>
                  <option value={4}>4 / 5 — Très bien</option>
                  <option value={3}>3 / 5 — Bien</option>
                  <option value={2}>2 / 5 — Moyen</option>
                  <option value={1}>1 / 5 — Décevant</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="review-comment">Ton retour</label>
                <textarea
                  id="review-comment"
                  className="textarea"
                  rows={3}
                  maxLength={2000}
                  value={comment}
                  onChange={(event) => setComment(event.target.value)}
                  placeholder="Ce que le guide t’a apporté..."
                />
              </div>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting}
              >
                {submitting ? "Envoi..." : "Envoyer mon avis"}
              </button>
            </form>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
