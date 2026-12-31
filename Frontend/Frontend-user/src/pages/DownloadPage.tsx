import { ArrowRight } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { downloadEndpointUrl } from "../api/endpoints";

export function DownloadPage() {
  const { token } = useParams<{ token: string }>();

  if (!token) {
    return (
      <section className="card">
        <div className="alert alert-error">Lien de téléchargement invalide.</div>
        <Link to="/" className="btn btn-outline">
          Retour à l’accueil
        </Link>
      </section>
    );
  }

  return (
    <section className="card">
      <h1 className="title-xl">Ton guide est prêt</h1>
      <p className="summary">
        Clique ci-dessous pour télécharger ton fichier PDF personnalisé.
      </p>
      <div className="section-stack" style={{ gap: 12 }}>
        <a href={downloadEndpointUrl(token)} className="btn btn-primary">
          Télécharger le PDF
          <ArrowRight size={16} aria-hidden="true" />
        </a>
        <Link to="/downloads/resend" className="btn btn-outline">
          Lien expiré ? Recevoir un nouveau lien
        </Link>
      </div>
    </section>
  );
}
