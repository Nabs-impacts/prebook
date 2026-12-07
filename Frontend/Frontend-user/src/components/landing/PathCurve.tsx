import { useEffect, useRef } from "react";

interface PathCurveProps {
  drawn: boolean;
}

export function PathCurve({ drawn }: PathCurveProps) {
  const pathRef = useRef<SVGPathElement | null>(null);

  useEffect(() => {
    const path = pathRef.current;
    if (!path || typeof path.getTotalLength !== "function") {
      return;
    }
    const length = path.getTotalLength();
    path.style.strokeDasharray = String(length);
    if (
      drawn ||
      (typeof window !== "undefined" &&
        typeof window.matchMedia === "function" &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches)
    ) {
      path.style.strokeDashoffset = "0";
    } else {
      path.style.strokeDashoffset = String(length);
    }
  }, [drawn]);

  return (
    <svg
      className="route"
      viewBox="0 0 360 740"
      aria-hidden="true"
      focusable="false"
    >
      <path
        ref={pathRef}
        className="route-line"
        d="M44,56 C44,112 94,112 94,168 C94,224 34,224 34,302 C34,370 94,370 94,437 C94,504 34,504 34,571 C34,616 64,627 64,672"
        fill="none"
        strokeWidth="14"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="44" cy="56" r="24" fill="#dbe8fb" />
      <circle cx="44" cy="56" r="11" fill="#1f7cf6" />
    </svg>
  );
}
