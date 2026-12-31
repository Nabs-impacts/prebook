import { Fragment } from "react";
import type { LandingHero } from "../../content/landing";
import type { EbookDetail } from "../../types/api";
import { Highlight } from "./Highlight";
import { VideoPreview } from "./VideoPreview";

interface HeroSectionProps {
  hero: LandingHero;
  ebook: EbookDetail;
  isFree?: boolean;
}

export function HeroSection({ hero, ebook, isFree = false }: HeroSectionProps) {
  return (
    <section className="hero" id="top" aria-labelledby="landing-title">
      <h1 className="hero-title" id="landing-title">
        {hero.titleLines.map((line, lineIndex) => (
          <Fragment key={`line-${lineIndex}`}>
            {lineIndex > 0 ? <br /> : null}
            {line.map((run, runIndex) =>
              run.highlight ? (
                <Highlight key={`run-${runIndex}`}>{run.text}</Highlight>
              ) : (
                <Fragment key={`run-${runIndex}`}>{run.text}</Fragment>
              ),
            )}
          </Fragment>
        ))}
      </h1>
      <p className="hero-subtitle">
        {hero.subtitleLines.map((line, index) => (
          <Fragment key={`sub-${index}`}>
            {index > 0 ? <br /> : null}
            {line}
          </Fragment>
        ))}
      </p>

      <VideoPreview ebook={ebook} />

      <div className="hero-bullets">
        {hero.bullets.map((bullet, index) => (
          <span className="hero-bullet" key={`bullet-${index}`}>
            {bullet}
          </span>
        ))}
      </div>

      <a href="#prix" id="hero-cta" className="buy-button hero-cta">
        <span>{isFree ? hero.freeCtaLabel : hero.ctaLabel}</span>
        <span aria-hidden="true" className="buy-button-arrow">
          →
        </span>
      </a>
    </section>
  );
}
