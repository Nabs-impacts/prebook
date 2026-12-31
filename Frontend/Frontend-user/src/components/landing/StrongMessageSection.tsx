import { ArrowRight } from "lucide-react";
import type { LandingStrongMessage } from "../../content/landing";
import { Highlight } from "./Highlight";
import { RichText } from "./RichText";

interface StrongMessageSectionProps {
  message: LandingStrongMessage;
  ctaHref?: string;
  isFree?: boolean;
}

export function StrongMessageSection({
  message,
  ctaHref = "#prix",
  isFree = false,
}: StrongMessageSectionProps) {
  return (
    <section
      className="landing-section strong-message"
      aria-labelledby="strong-title"
    >
      <div className="stmt-title">
        <h2 className="strong-title" id="strong-title">
          {message.titleLines.map((line, lineIndex) => (
            <span className="strong-title-line" key={`strong-line-${lineIndex}`}>
              {line.map((run, runIndex) =>
                run.highlight ? (
                  <Highlight key={`strong-run-${runIndex}`}>{run.text}</Highlight>
                ) : (
                  <span key={`strong-run-${runIndex}`}>{run.text}</span>
                ),
              )}
            </span>
          ))}
        </h2>
      </div>

      <div className="strong-card">
        {message.paragraphs.map((runs, index) => (
          <p className="strong-paragraph" key={`strong-paragraph-${index}`}>
            <RichText runs={runs} />
          </p>
        ))}
      </div>

      <a href={ctaHref} className="buy-button">
        <span>{isFree ? message.freeCtaLabel : message.ctaLabel}</span>
        <span aria-hidden="true" className="buy-button-arrow">
          <ArrowRight size={18} />
        </span>
      </a>
    </section>
  );
}
