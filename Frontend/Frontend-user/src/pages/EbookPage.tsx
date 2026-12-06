import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import { fetchEbookDetail } from "../api/endpoints";
import { EbookSalesView } from "../components/EbookSalesView";
import { StandardPage } from "../components/StandardPage";
import type { EbookDetail } from "../types/api";

export function EbookPage() {
  const { slug } = useParams<{ slug: string }>();
  const [ebook, setEbook] = useState<EbookDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) {
      setError("Ebook introuvable.");
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetchEbookDetail(slug, controller.signal)
      .then((data) => {
        setEbook(data);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Impossible de charger cet ebook.");
        }
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, [slug]);

  if (loading) {
    return (
      <StandardPage>
        <section className="card">
          <p className="muted" style={{ margin: 0 }}>
            Chargement...
          </p>
        </section>
      </StandardPage>
    );
  }

  if (error || !ebook) {
    return (
      <StandardPage>
        <section className="card">
          <div className="alert alert-error">{error ?? "Ebook introuvable."}</div>
          <Link to="/" className="btn btn-secondary">
            Retour à l'accueil
          </Link>
        </section>
      </StandardPage>
    );
  }

  return <EbookSalesView ebook={ebook} />;
}
