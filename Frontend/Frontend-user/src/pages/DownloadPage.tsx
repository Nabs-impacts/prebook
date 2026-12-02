import { Link, useParams } from "react-router-dom";
import { downloadEndpointUrl } from "../api/endpoints";

export function DownloadPage() {
  const { token } = useParams<{ token: string }>();

  if (!token) {
    return (
      <section className="card">
        <div className="alert alert-error">Lien de téléchargement invalide.</div>
        <Link to="/" className="btn btn-secondary">
          Retour à l'accueil
        </Link>
      </section>
    );
  }

  return (
    <section className="card" style={{ maxWidth: 540, margin: "0 auto" }}>
      <h1 className="title-xl">Télécharger votre ebook</h1>
      <p className="muted">
        Cliquez ci-dessous pour lancer le téléchargement de votre fichier PDF
        personnalisé.
      </p>
      <div className="actions-row">
        <a
          href={downloadEndpointUrl(token)}
          className="btn btn-primary"
          style={{ width: "auto" }}
        >
          Télécharger le PDF
        </a>
        <Link to="/downloads/resend" className="btn btn-secondary">
          Lien expiré ?
        </Link>
      </div>
    </section>
  );
}
