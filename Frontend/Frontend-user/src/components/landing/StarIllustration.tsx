import { useId } from "react";

export function StarIllustration() {
  const rawId = useId();
  const uid = rawId.replace(/[^a-zA-Z0-9]/g, "");
  const face = `star-face-${uid}`;
  const side = `star-side-${uid}`;
  const shine = `star-shine-${uid}`;
  const shadow = `star-shadow-${uid}`;

  return (
    <svg
      className="path-star"
      viewBox="0 0 200 200"
      role="img"
      aria-label="Étoile dorée"
    >
      <defs>
        <linearGradient id={face} x1="0" y1="0" x2="0.35" y2="1">
          <stop offset="0" stopColor="#FFE27A" />
          <stop offset="0.55" stopColor="#F7B733" />
          <stop offset="1" stopColor="#F59E0B" />
        </linearGradient>
        <linearGradient id={side} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#D97706" />
          <stop offset="1" stopColor="#B45309" />
        </linearGradient>
        <linearGradient id={shine} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#FFFFFF" stopOpacity="0.85" />
          <stop offset="1" stopColor="#FFFFFF" stopOpacity="0" />
        </linearGradient>
        <filter id={shadow} x="-40%" y="-40%" width="180%" height="180%">
          <feDropShadow
            dx="0"
            dy="10"
            stdDeviation="10"
            floodColor="#F59E0B"
            floodOpacity="0.35"
          />
        </filter>
      </defs>
      <ellipse cx="104" cy="188" rx="56" ry="12" fill="#0A0A0A" opacity="0.08" />
      <path
        d="M100 22 L121.2 78.9 L181.8 81.4 L134.2 119.1 L150.5 177.6 L100 144 L49.5 177.6 L65.8 119.1 L18.2 81.4 L78.8 78.9 Z"
        fill={`url(#${side})`}
        transform="translate(7 9)"
        opacity="0.9"
      />
      <path
        d="M100 22 L121.2 78.9 L181.8 81.4 L134.2 119.1 L150.5 177.6 L100 144 L49.5 177.6 L65.8 119.1 L18.2 81.4 L78.8 78.9 Z"
        fill={`url(#${face})`}
        filter={`url(#${shadow})`}
      />
      <path
        d="M100 22 L121.2 78.9 L100 100 L78.8 78.9 Z"
        fill={`url(#${shine})`}
      />
      <path
        d="M100 100 L134.2 119.1 L100 144 L65.8 119.1 Z"
        fill="#FFFFFF"
        opacity="0.16"
      />
    </svg>
  );
}
