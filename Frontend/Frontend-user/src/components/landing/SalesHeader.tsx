import type { LandingCreator } from "../../content/landing";

interface SalesHeaderProps {
  creator: LandingCreator;
  ctaLabel: string;
  onBuy: () => void;
}

function VerifiedBadge() {
  return (
    <svg
      className="verified-badge"
      viewBox="0 0 24 24"
      width="16"
      height="16"
      role="img"
      aria-label="Compte vérifié"
    >
      <path
        fill="currentColor"
        d="M12 2.4 14.5 4l3 .1 1 2.8 2.4 1.8-1 2.8 1 2.8-2.4 1.8-1 2.8-3 .1L12 21.6 9.5 20l-3-.1-1-2.8L3.1 15.3l1-2.8-1-2.8 2.4-1.8 1-2.8 3-.1z"
      />
      <path
        fill="#FFFFFF"
        d="m10.7 15.2-2.9-2.9 1.4-1.4 1.5 1.5 4.1-4.1 1.4 1.4z"
      />
    </svg>
  );
}

export function SalesHeader({ creator, ctaLabel, onBuy }: SalesHeaderProps) {
  return (
    <header className="sales-header">
      <div className="sales-header-inner">
        <div className="creator-identity">
          <img
            className="creator-avatar"
            src={creator.avatarUrl}
            alt={`Avatar de ${creator.name}`}
            width={40}
            height={40}
            loading="eager"
          />
          <div className="creator-meta">
            <p className="creator-name-line">
              <span className="creator-name">{creator.name}</span>
              {creator.verified ? <VerifiedBadge /> : null}
            </p>
            <p className="creator-followers">{creator.followersLabel}</p>
          </div>
        </div>
        <button type="button" className="header-cta" onClick={onBuy}>
          {ctaLabel}
        </button>
      </div>
    </header>
  );
}
