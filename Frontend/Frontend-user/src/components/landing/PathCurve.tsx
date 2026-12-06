import { useEffect, useRef } from "react";

export function PathCurve() {
  const pathRef = useRef<SVGPathElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);

  useEffect(() => {
    const path = pathRef.current;
    const svg = svgRef.current;
    const container = svg?.parentElement;
    if (!path || !container) {
      return;
    }

    const length = path.getTotalLength();
    path.style.strokeDasharray = String(length);

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      path.style.strokeDashoffset = "0";
      return;
    }

    path.style.strokeDashoffset = String(length);
    let frame = 0;

    const update = () => {
      frame = 0;
      const rect = container.getBoundingClientRect();
      const viewportHeight = window.innerHeight || 1;
      const travel = rect.height + viewportHeight * 0.4;
      const progress = Math.min(
        1,
        Math.max(0, (viewportHeight * 0.85 - rect.top) / travel),
      );
      path.style.strokeDashoffset = String(length * (1 - progress));
    };

    const onScroll = () => {
      if (frame !== 0) {
        return;
      }
      frame = window.requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);

    return () => {
      if (frame !== 0) {
        window.cancelAnimationFrame(frame);
      }
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  return (
    <svg
      ref={svgRef}
      className="path-visual"
      viewBox="0 0 600 1320"
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        ref={pathRef}
        className="path-line"
        d="M 42 28 C 190 140 60 290 150 440 C 230 570 60 670 140 820 C 220 960 70 1060 150 1200 C 175 1250 170 1280 160 1302"
        fill="none"
        strokeWidth="14"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}
