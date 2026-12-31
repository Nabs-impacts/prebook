import { useEffect } from "react";
import { resolveAssetUrl } from "../api/client";
import type { EbookDetail } from "../types/api";

function ensureMeta(attribute: "name" | "property", key: string): HTMLMetaElement {
  const existing = document.head.querySelector<HTMLMetaElement>(
    `meta[${attribute}="${key}"]`,
  );
  if (existing) {
    return existing;
  }
  const meta = document.createElement("meta");
  meta.setAttribute(attribute, key);
  document.head.appendChild(meta);
  return meta;
}

function ensureCanonical(): HTMLLinkElement {
  const existing = document.head.querySelector<HTMLLinkElement>(
    'link[rel="canonical"]',
  );
  if (existing) {
    return existing;
  }
  const link = document.createElement("link");
  link.rel = "canonical";
  document.head.appendChild(link);
  return link;
}

export function useEbookSeo(ebook: EbookDetail, creatorName: string): void {
  useEffect(() => {
    const fullTitle = `${ebook.title} — ${creatorName}`;
    const description = (ebook.summary || ebook.description).slice(0, 300);
    const absoluteCover = new URL(
      resolveAssetUrl(ebook.cover_url),
      window.location.href,
    ).href;
    const canonical = window.location.href;

    document.title = fullTitle;
    document.documentElement.lang = "fr";
    ensureCanonical().href = canonical;

    ensureMeta("name", "description").content = description;
    ensureMeta("property", "og:type").content = "product";
    ensureMeta("property", "og:title").content = fullTitle;
    ensureMeta("property", "og:description").content = description;
    ensureMeta("property", "og:image").content = absoluteCover;
    ensureMeta("property", "og:url").content = canonical;
    ensureMeta("property", "og:site_name").content = creatorName;
    ensureMeta("name", "twitter:card").content = "summary_large_image";
    ensureMeta("name", "twitter:title").content = fullTitle;
    ensureMeta("name", "twitter:description").content = description;
    ensureMeta("name", "twitter:image").content = absoluteCover;

    const product: Record<string, unknown> = {
      "@context": "https://schema.org",
      "@type": "Product",
      name: ebook.title,
      description,
      image: [absoluteCover],
      sku: ebook.slug,
      brand: { "@type": "Brand", name: creatorName },
      offers: {
        "@type": "Offer",
        price: ebook.price,
        priceCurrency: "XOF",
        availability: "https://schema.org/InStock",
        url: canonical,
      },
    };

    if (ebook.price === 0) {
      product.isAccessibleForFree = true;
    }

    if (
      ebook.average_rating !== null &&
      ebook.reviews_count !== null &&
      ebook.reviews_count > 0
    ) {
      product.aggregateRating = {
        "@type": "AggregateRating",
        ratingValue: ebook.average_rating,
        reviewCount: ebook.reviews_count,
      };
    }

    const script = document.createElement("script");
    script.type = "application/ld+json";
    script.dataset.seo = "product";
    script.textContent = JSON.stringify(product);
    document.head.appendChild(script);

    return () => {
      script.remove();
    };
  }, [ebook, creatorName]);
}

export function usePageTitle(title: string, description?: string): void {
  useEffect(() => {
    document.title = title;
    if (description) {
      ensureMeta("name", "description").content = description;
    }
  }, [title, description]);
}
