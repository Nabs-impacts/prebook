import { Link } from "react-router-dom";
import type { LandingFooter } from "../../content/landing";

interface LandingFooterProps {
  footer: LandingFooter;
  creatorName: string;
}

export function LandingFooter({ footer, creatorName }: LandingFooterProps) {
  const year = new Date().getFullYear();

  return (
    <footer className="landing-footer">
      <p className="landing-copyright">
        © {year} {creatorName}
      </p>
      <nav className="landing-legal-links" aria-label="Liens légaux">
        {footer.links.map((link, index) => (
          <span key={link.href}>
            {index > 0 ? (
              <span className="landing-legal-separator" aria-hidden="true">
                ·
              </span>
            ) : null}
            <Link to={link.href}>{link.label}</Link>
          </span>
        ))}
      </nav>
    </footer>
  );
}
