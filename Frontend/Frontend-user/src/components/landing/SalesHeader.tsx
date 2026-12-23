import type { LandingCreator } from "../../content/landing";

interface SalesHeaderProps {
  creator: LandingCreator;
  ctaLabel: string;
  ctaHref?: string;
}

export function VerifiedBadge() {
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
        d="M12 1.2l2.3 1.5 2.7-.4 1.2 2.5 2.5 1.2-.4 2.7L21.8 12l-1.5 2.3.4 2.7-2.5 1.2-1.2 2.5-2.7-.4L12 21.8l-2.3-1.5-2.7.4-1.2-2.5-2.5-1.2.4-2.7L2.2 12l1.5-2.3-.4-2.7 2.5-1.2 1.2-2.5 2.7.4z"
      />
      <path
        d="M7.8 12.3l3 3 5.5-6"
        fill="none"
        stroke="#ffffff"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function SalesHeader({
  creator,
  ctaLabel,
  ctaHref = "#prix",
}: SalesHeaderProps) {
  return (
    <header className="sales-header">
      <div className="sales-header-inner">
        <a href="#top" className="creator-identity">
          <img
            className="creator-avatar"
            src={creator.avatarUrl}
            alt={`Avatar de ${creator.name}`}
            width={36}
            height={36}
            loading="eager"
          />
          <div className="creator-meta">
            <p className="creator-name-line">
              <span className="creator-name">{creator.name}</span>
              {creator.verified ? <VerifiedBadge /> : null}
            </p>
            {creator.followersLabel ? (
              <p className="creator-followers">{creator.followersLabel}</p>
            ) : null}
          </div>
        </a>
        <a href={ctaHref} className="header-cta">
          {ctaLabel}
        </a>
      </div>
    </header>
  );
}
