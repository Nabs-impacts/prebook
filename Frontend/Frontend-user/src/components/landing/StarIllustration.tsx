import { useId } from "react";

export function StarIllustration() {
  const rawId = useId();
  const uid = rawId.replace(/[^a-zA-Z0-9]/g, "");
  const face = `star-face-${uid}`;
  const shadow = `star-shadow-${uid}`;

  return (
    <svg
      className="path-star"
      viewBox="0 0 120 124"
      role="img"
      aria-label="Étoile dorée"
    >
      <defs>
        <linearGradient id={face} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffe27a" />
          <stop offset="0.55" stopColor="#f7b500" />
          <stop offset="1" stopColor="#d98a00" />
        </linearGradient>
        <filter id={shadow} x="-30%" y="-30%" width="160%" height="160%">
          <feDropShadow
            dx="0"
            dy="8"
            stdDeviation="6"
            floodColor="#0a0a0a"
            floodOpacity="0.22"
          />
        </filter>
      </defs>
      <path
        transform="translate(0 9)"
        d="M60 6 L75 42 L114 45 L84 70 L94 108 L60 87 L26 108 L36 70 L6 45 L45 42 Z"
        fill="#7a4a00"
        stroke="#7a4a00"
        strokeWidth="10"
        strokeLinejoin="round"
      />
      <path
        d="M60 6 L75 42 L114 45 L84 70 L94 108 L60 87 L26 108 L36 70 L6 45 L45 42 Z"
        fill={`url(#${face})`}
        stroke="#e39a00"
        strokeWidth="10"
        strokeLinejoin="round"
        filter={`url(#${shadow})`}
      />
    </svg>
  );
}
