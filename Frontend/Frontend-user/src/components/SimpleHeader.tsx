import { Link } from "react-router-dom";
import { provisionalLandingContent } from "../content/landing";
import { VerifiedBadge } from "./landing/SalesHeader";

export function SimpleHeader() {
  const { creator } = provisionalLandingContent;

  return (
    <header className="sales-header">
      <div className="sales-header-inner">
        <Link to="/" className="creator-identity">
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
        </Link>
        <Link to="/downloads/resend" className="header-cta">
          Retrouver mon achat
        </Link>
      </div>
    </header>
  );
}
