import { useEffect, useRef, useState } from "react";
import type { LandingPath } from "../../content/landing";
import { Highlight } from "./Highlight";
import { PathCurve } from "./PathCurve";
import { RevealBlock } from "./RevealBlock";
import { StarIllustration } from "./StarIllustration";
import { ValueTag } from "./ValueTag";

interface PathSectionProps {
  path: LandingPath;
  productName: string;
}

export function PathSection({ path, productName }: PathSectionProps) {
  const routeRef = useRef<HTMLDivElement | null>(null);
  const [drawn, setDrawn] = useState(() => {
    if (typeof window === "undefined") {
      return true;
    }
    if (typeof IntersectionObserver === "undefined") {
      return true;
    }
    if (
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return true;
    }
    return false;
  });

  useEffect(() => {
    if (drawn) {
      return;
    }
    const element = routeRef.current;
    if (!element || typeof IntersectionObserver === "undefined") {
      setDrawn(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setDrawn(true);
            observer.disconnect();
            break;
          }
        }
      },
      { threshold: 0.25 },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [drawn]);

  const startsWithPunctuation = /^[,.;:!?]/.test(path.titleAfter);
  const leadingPunctuation = startsWithPunctuation ? path.titleAfter[0] : "";
  const restTitleAfter = startsWithPunctuation
    ? path.titleAfter.slice(1).trimStart()
    : path.titleAfter;

  return (
    <section className="path-section" aria-labelledby="path-title">
      <RevealBlock>
        <h2 className="learn-h" id="path-title">
          {path.titleBefore}{" "}
          <span className="learn-h-product">
            <Highlight>{productName}</Highlight>
            {leadingPunctuation}
          </span>
          {restTitleAfter ? (
            <>
              <br />
              {restTitleAfter}
            </>
          ) : null}
        </h2>
      </RevealBlock>
      <div
        ref={routeRef}
        className={drawn ? "route-wrap in" : "route-wrap"}
        id="route"
      >
        <PathCurve drawn={drawn} />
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
