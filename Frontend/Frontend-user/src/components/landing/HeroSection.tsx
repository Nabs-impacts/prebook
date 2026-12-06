import type { LandingHero } from "../../content/landing";
import type { EbookDetail } from "../../types/api";
import { BuyButton } from "./BuyButton";
import { Highlight } from "./Highlight";
import { VideoPreview } from "./VideoPreview";

interface HeroSectionProps {
  hero: LandingHero;
  ebook: EbookDetail;
  onBuy: () => void;
}

export function HeroSection({ hero, ebook, onBuy }: HeroSectionProps) {
  return (
    <section className="hero" aria-labelledby="landing-title">
      <h1 className="hero-title" id="landing-title">
        {hero.titleLines.map((line, lineIndex) => (
          <span className="hero-line" key={`line-${lineIndex}`}>
            {line.map((run, runIndex) =>
              run.highlight ? (
                <Highlight key={`run-${runIndex}`}>{run.text}</Highlight>
              ) : (
                <span key={`run-${runIndex}`}>{run.text}</span>
              ),
            )}
          </span>
        ))}
      </h1>
      <p className="hero-subtitle">{hero.subtitle}</p>

      <VideoPreview
        ebook={ebook}
        hint={hero.videoHint}
        playLabel={hero.videoPlayLabel}
      />

      <div className="hero-bullets">
        {hero.bullets.map((bullet, index) => (
          <span className="hero-bullet" key={`bullet-${index}`}>
            {bullet}
          </span>
        ))}
      </div>

      <BuyButton label={hero.ctaLabel} onClick={onBuy} className="hero-cta" />
      <div id="hero-sentinel" aria-hidden="true" />
    </section>
  );
}
