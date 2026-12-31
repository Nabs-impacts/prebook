import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
} from "react";
import { Star } from "lucide-react";
import type { LandingTestimonial } from "../../content/landing";

interface TestimonialCarouselProps {
  testimonials: LandingTestimonial[];
  previousLabel: string;
  nextLabel: string;
  slideLabelTemplate: string;
  dotLabelTemplate: string;
  regionLabel: string;
}

function formatTemplate(
  template: string,
  index: number,
  total: number,
): string {
  return template
    .replace("{index}", String(index))
    .replace("{total}", String(total));
}

export function TestimonialCarousel({
  testimonials,
  previousLabel,
  nextLabel,
  slideLabelTemplate,
  dotLabelTemplate,
  regionLabel,
}: TestimonialCarouselProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const trackRef = useRef<HTMLUListElement | null>(null);
  const slideRefs = useRef<Array<HTMLLIElement | null>>([]);
  const activeIndexRef = useRef(0);

  const fitTrackHeight = useCallback((index: number) => {
    const track = trackRef.current;
    const slide = slideRefs.current[index];
    if (!track || !slide) {
      return;
    }
    if (slide.offsetHeight > 0) {
      track.style.height = `${slide.offsetHeight}px`;
    }
  }, []);

  const pauseInactiveVideos = useCallback((nextIndex: number) => {
    if (nextIndex === activeIndexRef.current) {
      return;
    }
    const track = trackRef.current;
    if (!track) {
      return;
    }
    track.querySelectorAll("video").forEach((video) => {
      video.pause();
    });
  }, []);

  const goTo = useCallback(
    (index: number) => {
      const total = testimonials.length;
      if (total === 0) {
        return;
      }
      const nextIndex = Math.min(Math.max(index, 0), total - 1);
      pauseInactiveVideos(nextIndex);
      activeIndexRef.current = nextIndex;
      setActiveIndex(nextIndex);
      fitTrackHeight(nextIndex);
      const track = trackRef.current;
      const slide = slideRefs.current[nextIndex];
      if (!track || !slide) {
        return;
      }
      const target =
        slide.offsetLeft - (track.clientWidth - slide.clientWidth) / 2;
      if (typeof track.scrollTo === "function") {
        track.scrollTo({ left: target, behavior: "smooth" });
      } else {
        track.scrollLeft = target;
      }
    },
    [fitTrackHeight, pauseInactiveVideos, testimonials.length],
  );

  useEffect(() => {
    fitTrackHeight(activeIndexRef.current);
    const onResize = () => fitTrackHeight(activeIndexRef.current);
    window.addEventListener("resize", onResize);
    if (document.fonts?.ready) {
      void document.fonts.ready.then(() => {
        fitTrackHeight(activeIndexRef.current);
      });
    }
    return () => window.removeEventListener("resize", onResize);
  }, [fitTrackHeight, testimonials]);

  useEffect(() => {
    const track = trackRef.current;
    if (!track) {
      return;
    }
    let timer = 0;

    const update = () => {
      const center = track.scrollLeft + track.clientWidth / 2;
      let nearest = 0;
      let bestDistance = Number.POSITIVE_INFINITY;
      slideRefs.current.forEach((slide, index) => {
        if (!slide) {
          return;
        }
        const middle = slide.offsetLeft + slide.clientWidth / 2;
        const distance = Math.abs(middle - center);
        if (distance < bestDistance) {
          bestDistance = distance;
          nearest = index;
        }
      });
      pauseInactiveVideos(nearest);
      activeIndexRef.current = nearest;
      setActiveIndex(nearest);
      fitTrackHeight(nearest);
    };

    const onScroll = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(update, 60);
    };

    track.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.clearTimeout(timer);
      track.removeEventListener("scroll", onScroll);
    };
  }, [fitTrackHeight, pauseInactiveVideos]);

  const handleKeyDown = (event: KeyboardEvent<HTMLUListElement>) => {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      goTo(activeIndex + 1);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      goTo(activeIndex - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      goTo(0);
    } else if (event.key === "End") {
      event.preventDefault();
      goTo(testimonials.length - 1);
    }
  };

  if (testimonials.length === 0) {
    return null;
  }

  const total = testimonials.length;

  return (
    <div className="carousel">
      <ul
        className="carousel-track"
        ref={trackRef}
        tabIndex={0}
        role="region"
        aria-roledescription="carrousel"
        aria-label={regionLabel}
        onKeyDown={handleKeyDown}
      >
        {testimonials.map((testimonial, index) => {
          const isCard = Boolean(testimonial.paragraphs && testimonial.author);
          const slideKey =
            testimonial.src || testimonial.author || `slide-${index}`;
          const safeRating = Math.max(
            1,
            Math.min(5, testimonial.rating ?? 5),
          );

          return (
            <li
              className={isCard ? "carousel-slide is-card" : "carousel-slide"}
              key={`${slideKey}-${index}`}
              ref={(node) => {
                slideRefs.current[index] = node;
              }}
              role="group"
              aria-roledescription="diapositive"
              aria-label={formatTemplate(slideLabelTemplate, index + 1, total)}
            >
              {isCard ? (
                <article className="testimonial-card">
                  <div className="testimonial-head">
                    <div
                      className="testimonial-avatar"
                      style={{
                        backgroundColor: testimonial.avatarColor || "#0f172a",
                      }}
                      aria-hidden="true"
                    >
                      {testimonial.initials ||
                        (testimonial.author ? testimonial.author[0] : "")}
                    </div>
                    <div className="testimonial-author-block">
                      <p className="testimonial-author">{testimonial.author}</p>
                      {testimonial.location ? (
                        <p className="testimonial-location">
                          {testimonial.location}
                        </p>
                      ) : null}
                    </div>
                    <div
                      className="testimonial-stars"
                      aria-label={`${safeRating} sur 5`}
                    >
                      {Array.from({ length: 5 }, (_, starIndex) => (
                        <Star
                          key={starIndex}
                          size={14}
                          aria-hidden="true"
                          fill={
                            starIndex < safeRating ? "currentColor" : "none"
                          }
                          className={
                            starIndex < safeRating
                              ? "star-filled"
                              : "star-empty"
                          }
                        />
                      ))}
                    </div>
                  </div>
                  <div className="testimonial-body">
                    {testimonial.paragraphs?.map((paragraph, pIndex) => (
                      <p key={pIndex}>{paragraph}</p>
                    ))}
                  </div>
                  {testimonial.date ? (
                    <p className="testimonial-date">{testimonial.date}</p>
                  ) : null}
                </article>
              ) : testimonial.videoUrl ? (
                <video
                  controls
                  playsInline
                  preload="metadata"
                  width={testimonial.width}
                  height={testimonial.height}
                  poster={testimonial.src}
                  src={testimonial.videoUrl}
                  onLoadedMetadata={() => {
                    if (index === activeIndexRef.current) {
                      fitTrackHeight(index);
                    }
                  }}
                />
              ) : (
                <img
                  src={testimonial.src}
                  alt={testimonial.alt}
                  width={testimonial.width}
                  height={testimonial.height}
                  loading="lazy"
                  decoding="async"
                  onLoad={() => {
                    if (index === activeIndexRef.current) {
                      fitTrackHeight(index);
                    }
                  }}
                />
              )}
            </li>
          );
        })}
      </ul>

      <div className="carousel-controls">
        <button
          type="button"
          className="carousel-arrow"
          aria-label={previousLabel}
          onClick={() => goTo(activeIndex - 1)}
          disabled={activeIndex === 0}
        >
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path
              fill="none"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15 5l-7 7 7 7"
            />
          </svg>
        </button>

        <div className="carousel-dots">
          {testimonials.map((testimonial, index) => {
            const dotKey =
              testimonial.src || testimonial.author || `dot-${index}`;
            return (
              <button
                type="button"
                key={`${dotKey}-dot-${index}`}
                className={
                  index === activeIndex
                    ? "carousel-dot is-active"
                    : "carousel-dot"
                }
                aria-label={formatTemplate(dotLabelTemplate, index + 1, total)}
                aria-current={index === activeIndex ? "true" : undefined}
                onClick={() => goTo(index)}
              />
            );
          })}
        </div>

        <button
          type="button"
          className="carousel-arrow"
          aria-label={nextLabel}
          onClick={() => goTo(activeIndex + 1)}
          disabled={activeIndex === total - 1}
        >
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path
              fill="none"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9 5l7 7-7 7"
            />
          </svg>
        </button>
      </div>
    </div>
  );
}
