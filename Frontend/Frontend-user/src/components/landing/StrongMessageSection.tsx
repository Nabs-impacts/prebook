import type { LandingStrongMessage } from "../../content/landing";
import { BuyButton } from "./BuyButton";
import { Highlight } from "./Highlight";
import { RichText } from "./RichText";

interface StrongMessageSectionProps {
  message: LandingStrongMessage;
  onBuy: () => void;
}

export function StrongMessageSection({
  message,
  onBuy,
}: StrongMessageSectionProps) {
  return (
    <section
      className="landing-section strong-message"
      aria-labelledby="strong-title"
    >
      <h2 className="section-title strong-title" id="strong-title">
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

      <div className="strong-card">
        {message.paragraphs.map((runs, index) => (
          <p className="strong-paragraph" key={`strong-paragraph-${index}`}>
            <RichText runs={runs} />
          </p>
        ))}
      </div>

      <BuyButton label={message.ctaLabel} onClick={onBuy} />
    </section>
  );
}
