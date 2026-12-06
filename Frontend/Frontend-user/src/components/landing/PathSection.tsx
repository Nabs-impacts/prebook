import type { LandingPath } from "../../content/landing";
import { buildHighlightRuns } from "../../lib/highlight";
import { Highlight } from "./Highlight";
import { PathCurve } from "./PathCurve";
import { StarIllustration } from "./StarIllustration";
import { ValueTag } from "./ValueTag";

interface PathSectionProps {
  path: LandingPath;
  productName: string;
  highlightWords: string[];
}

export function PathSection({
  path,
  productName,
  highlightWords,
}: PathSectionProps) {
  return (
    <section className="landing-section path-section" aria-labelledby="path-title">
      <h2 className="section-title section-title-left" id="path-title">
        {path.titleBefore}{" "}
        {buildHighlightRuns(productName, highlightWords).map((run, index) =>
          run.highlight ? (
            <Highlight key={`product-${index}`}>{run.text}</Highlight>
          ) : (
            <span key={`product-${index}`}>{run.text}</span>
          ),
        )}
        {path.titleAfter}
      </h2>
      <div className="path-canvas">
        <span className="path-dot" aria-hidden="true" />
        <PathCurve />
        <ol className="path-steps">
          {path.steps.map((step, index) => (
            <li className="path-step" key={`step-${index}`}>
              <span className="path-step-number" aria-hidden="true">
                {index + 1}
              </span>
              <p className="path-step-title">{step.title}</p>
              <ValueTag value={step.value} />
            </li>
          ))}
        </ol>
        <StarIllustration />
      </div>
    </section>
  );
}
