import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, resolveAssetUrl } from "../api/client";
import { fetchEbookDetail, fetchEbooks } from "../api/endpoints";
import { EbookSalesView } from "../components/EbookSalesView";
import { StandardPage } from "../components/StandardPage";
import { useSiteSettings } from "../context/SettingsContext";
import { provisionalLandingContent } from "../content/landing";
import { formatPrice } from "../lib/format";
import type { EbookDetail, EbookListItem } from "../types/api";

export function HomePage() {
  const settings = useSiteSettings();
  const [items, setItems] = useState<EbookListItem[] | null>(null);
  const [singleEbook, setSingleEbook] = useState<EbookDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetchEbooks(1, 20, controller.signal)
      .then(async (list) => {
        setItems(list.items);
        if (list.items.length === 1 && list.items[0]) {
          const detail = await fetchEbookDetail(
            list.items[0].slug,
            controller.signal,
          );
          setSingleEbook(detail);
        } else {
          setSingleEbook(null);
        }
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Impossible de charger le catalogue.");
        }
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, []);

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

  if (error) {
    return (
      <StandardPage>
        <div className="alert alert-error">{error}</div>
      </StandardPage>
    );
  }

  if (singleEbook) {
    return <EbookSalesView ebook={singleEbook} />;
  }

  if (!items || items.length === 0) {
    return (
      <StandardPage>
        <section className="card">
          <h1 className="title-xl">Catalogue</h1>
          <p className="muted" style={{ margin: 0 }}>
            Aucun ebook disponible pour le moment.
          </p>
        </section>
      </StandardPage>
    );
  }

  return (
    <StandardPage>
      <div className="section-stack">
        <h1 className="title-xl" style={{ marginBottom: 0 }}>
          Ebooks disponibles
        </h1>
        <div className="catalog-grid">
          {items.map((item) => (
            <Link
              key={item.id}
              to={`/ebooks/${item.slug}`}
              className="card catalog-card"
            >
              <img src={resolveAssetUrl(item.cover_url)} alt={item.title} />
              <strong className="catalog-card-title">{item.title}</strong>
              <span className="muted">{item.summary}</span>
              <div className="catalog-card-footer">
                <strong className="catalog-card-price">
                  {item.price === 0
                    ? provisionalLandingContent.pricing.freePriceLabel
                    : formatPrice(item.price)}
                </strong>
                {item.purchases_count !== null &&
                  settings.show_purchases_count && (
                    <span className="muted">
                      {item.purchases_count} achats
                    </span>
                  )}
              </div>
            </Link>
          ))}
        </div>
      </div>
    </StandardPage>
  );
}
