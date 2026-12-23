import { useId } from "react";

interface FacetSpec {
  id: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  gx: number;
  gy: number;
  start: string;
  end: string;
}

interface RidgeSpec {
  x: number;
  y: number;
  color: string;
  opacity: number;
}

interface Point {
  x: number;
  y: number;
}

const CENTER = 64;

const FACETS: readonly FacetSpec[] = [
  { id: 0, x1: 64.0, y1: 30.0, x2: 72.35, y2: 52.51, gx: 68.2, gy: 41.3, start: "#936311", end: "#83570e" },
  { id: 1, x1: 72.35, y1: 52.51, x2: 96.34, y2: 53.49, gx: 84.3, gy: 53.0, start: "#fae08f", end: "#e3b64b" },
  { id: 2, x1: 96.34, y1: 53.49, x2: 77.51, y2: 68.39, gx: 86.9, gy: 60.9, start: "#85590f", end: "#774e0c" },
  { id: 3, x1: 77.51, y1: 68.39, x2: 83.98, y2: 91.51, gx: 80.7, gy: 80.0, start: "#8c5e10", end: "#7d530d" },
  { id: 4, x1: 83.98, y1: 91.51, x2: 64.0, y2: 78.2, gx: 74.0, gy: 84.9, start: "#996812", end: "#885c0f" },
  { id: 5, x1: 64.0, y1: 78.2, x2: 44.02, y2: 91.51, gx: 54.0, gy: 84.9, start: "#85590f", end: "#774e0c" },
  { id: 6, x1: 44.02, y1: 91.51, x2: 50.49, y2: 68.39, gx: 47.3, gy: 80.0, start: "#fef3c4", end: "#ecc258" },
  { id: 7, x1: 50.49, y1: 68.39, x2: 31.66, y2: 53.49, gx: 41.1, gy: 60.9, start: "#a16e14", end: "#8f6110" },
  { id: 8, x1: 31.66, y1: 53.49, x2: 55.65, y2: 52.51, gx: 43.7, gy: 53.0, start: "#fdeaa7", end: "#e8bd52" },
  { id: 9, x1: 55.65, y1: 52.51, x2: 64.0, y2: 30.0, gx: 59.8, gy: 41.3, start: "#fff8d6", end: "#f0c961" },
];

const RIDGES: readonly RidgeSpec[] = [
  { x: 64.0, y: 30.0, color: "#fff9e2", opacity: 0.55 },
  { x: 96.34, y: 53.49, color: "#fff9e2", opacity: 0.25 },
  { x: 83.98, y: 91.51, color: "#ffebc0", opacity: 0.16 },
  { x: 44.02, y: 91.51, color: "#ffebc0", opacity: 0.22 },
  { x: 31.66, y: 53.49, color: "#fff9e2", opacity: 0.48 },
];

const VALLEYS: readonly Point[] = [
  { x: 72.35, y: 52.51 },
  { x: 77.51, y: 68.39 },
  { x: 64.0, y: 78.2 },
  { x: 50.49, y: 68.39 },
  { x: 55.65, y: 52.51 },
];

const STAR_OUTLINE =
  "M 64.0,30.0 L 72.35,52.51 L 96.34,53.49 L 77.51,68.39 L 83.98,91.51 L 64.0,78.2 L 44.02,91.51 L 50.49,68.39 L 31.66,53.49 L 55.65,52.51 Z";

const DIAL_TICKS = Array.from({ length: 24 }, (_, index) => {
  const angle = ((index * 15 - 90) * Math.PI) / 180;
  const major = index % 6 === 0;
  const inner = major ? 43.2 : 45.2;
  const outer = 47.6;
  return {
    key: index,
    x1: Number((CENTER + inner * Math.cos(angle)).toFixed(2)),
    y1: Number((CENTER + inner * Math.sin(angle)).toFixed(2)),
    x2: Number((CENTER + outer * Math.cos(angle)).toFixed(2)),
    y2: Number((CENTER + outer * Math.sin(angle)).toFixed(2)),
    stroke: major ? "#f5d481" : "#ffffff",
    strokeWidth: major ? 1.1 : 0.7,
    strokeOpacity: major ? 0.42 : 0.18,
  };
});

export function StarIllustration() {
  const rawId = useId();
  const uid = rawId.replace(/[^a-zA-Z0-9]/g, "");
  const rimId = `star-rim-${uid}`;
  const bgId = `star-bg-${uid}`;
  const sheenId = `star-sheen-${uid}`;
  const bezelId = `star-bezel-${uid}`;
  const outerShadowId = `star-outer-shadow-${uid}`;
  const innerShadowId = `star-inner-shadow-${uid}`;

  return (
    <svg
      className="path-star"
      viewBox="0 0 128 128"
      role="img"
      aria-label="Étoile dorée"
    >
      <defs>
        {FACETS.map((facet) => (
          <linearGradient
            key={facet.id}
            id={`star-facet-${uid}-${facet.id}`}
            gradientUnits="userSpaceOnUse"
            x1={CENTER}
            y1={CENTER}
            x2={facet.gx}
            y2={facet.gy}
          >
            <stop offset="0" stopColor={facet.start} />
            <stop offset="1" stopColor={facet.end} />
          </linearGradient>
        ))}
        <linearGradient id={rimId} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#fff9e2" stopOpacity="0.95" />
          <stop offset="0.5" stopColor="#d49e35" stopOpacity="0.45" />
          <stop offset="1" stopColor="#6b4408" stopOpacity="0.75" />
        </linearGradient>
        <linearGradient id={bgId} x1="0.15" y1="0" x2="0.85" y2="1">
          <stop offset="0" stopColor="#27292e" />
          <stop offset="0.45" stopColor="#111215" />
          <stop offset="1" stopColor="#050506" />
        </linearGradient>
        <radialGradient id={sheenId} cx="32%" cy="22%" r="72%">
          <stop offset="0" stopColor="#ffe29a" stopOpacity="0.16" />
          <stop offset="0.52" stopColor="#1f7cf6" stopOpacity="0.05" />
          <stop offset="1" stopColor="#000000" stopOpacity="0" />
        </radialGradient>
        <linearGradient id={bezelId} x1="0.1" y1="0.05" x2="0.9" y2="0.95">
          <stop offset="0" stopColor="#fff0b8" />
          <stop offset="0.28" stopColor="#d4a03a" />
          <stop offset="0.55" stopColor="#5d400e" />
          <stop offset="0.8" stopColor="#c99532" />
          <stop offset="1" stopColor="#f7dc92" />
        </linearGradient>
        <filter id={outerShadowId} x="-28%" y="-28%" width="156%" height="168%">
          <feDropShadow
            dx="0"
            dy="2"
            stdDeviation="2"
            floodColor="#0a0a0a"
            floodOpacity="0.14"
          />
          <feDropShadow
            dx="0"
            dy="10"
            stdDeviation="9"
            floodColor="#0a0a0a"
            floodOpacity="0.26"
          />
        </filter>
        <filter id={innerShadowId} x="-25%" y="-25%" width="150%" height="150%">
          <feDropShadow
            dx="0"
            dy="2"
            stdDeviation="2.5"
            floodColor="#000000"
            floodOpacity="0.55"
          />
        </filter>
      </defs>
      <g filter={`url(#${outerShadowId})`}>
        <circle cx={CENTER} cy={CENTER} r="52.5" fill={`url(#${bgId})`} />
        <circle cx={CENTER} cy={CENTER} r="52.5" fill={`url(#${sheenId})`} />
        <circle
          cx={CENTER}
          cy={CENTER}
          r="51.2"
          fill="none"
          stroke={`url(#${bezelId})`}
          strokeWidth="1.6"
        />
        <circle
          cx={CENTER}
          cy={CENTER}
          r="49.2"
          fill="none"
          stroke="#ffffff"
          strokeWidth="0.55"
          strokeOpacity="0.12"
        />
      </g>
      <circle
        cx={CENTER}
        cy={CENTER}
        r="41"
        fill="none"
        stroke="#f5d481"
        strokeWidth="0.5"
        strokeOpacity="0.16"
      />
      {DIAL_TICKS.map((tick) => (
        <line
          key={tick.key}
          x1={tick.x1}
          y1={tick.y1}
          x2={tick.x2}
          y2={tick.y2}
          stroke={tick.stroke}
          strokeWidth={tick.strokeWidth}
          strokeLinecap="round"
          strokeOpacity={tick.strokeOpacity}
        />
      ))}
      <g filter={`url(#${innerShadowId})`} transform="translate(0 2.4)">
        {FACETS.map((facet) => {
          const fill = `url(#star-facet-${uid}-${facet.id})`;
          return (
            <polygon
              key={facet.id}
              points={`${CENTER},${CENTER} ${facet.x1},${facet.y1} ${facet.x2},${facet.y2}`}
              fill={fill}
              stroke={fill}
              strokeWidth="0.35"
              strokeLinejoin="round"
            />
          );
        })}
        {RIDGES.map((ridge) => (
          <line
            key={`${ridge.x}-${ridge.y}`}
            x1={CENTER}
            y1={CENTER}
            x2={ridge.x}
            y2={ridge.y}
            stroke={ridge.color}
            strokeWidth="0.55"
            strokeOpacity={ridge.opacity}
          />
        ))}
        {VALLEYS.map((valley) => (
          <line
            key={`${valley.x}-${valley.y}`}
            x1={CENTER}
            y1={CENTER}
            x2={valley.x}
            y2={valley.y}
            stroke="#3a2303"
            strokeWidth="0.5"
            strokeOpacity="0.32"
          />
        ))}
        <path
          d={STAR_OUTLINE}
          fill="none"
          stroke={`url(#${rimId})`}
          strokeWidth="0.7"
          strokeLinejoin="round"
        />
      </g>
    </svg>
  );
}
