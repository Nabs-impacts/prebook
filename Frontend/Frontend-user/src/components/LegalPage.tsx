import { Link } from "react-router-dom";
import type { LandingLegalPage } from "../content/landing";
import { usePageTitle } from "../hooks/useEbookSeo";

interface LegalPageProps {
  page: LandingLegalPage;
}

export function LegalPage({ page }: LegalPageProps) {
  usePageTitle(`${page.title} — Prebook`, page.paragraphs[0]);

  return (
    <section className="card">
      <h1 className="title-xl">{page.title}</h1>
      {page.paragraphs.map((paragraph, index) => (
        <p className="legal-paragraph" key={`legal-${index}`}>
          {paragraph}
        </p>
      ))}
      <div className="divider-top">
        <Link to="/" className="btn btn-outline">
          Retour à l’accueil
        </Link>
      </div>
    </section>
  );
}
