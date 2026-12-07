import { resolveAssetUrl } from "../../api/client";
import type { EbookDetail } from "../../types/api";

interface VideoPreviewProps {
  ebook: EbookDetail;
}

export function VideoPreview({ ebook }: VideoPreviewProps) {
  const video = ebook.video;
  const poster = resolveAssetUrl(video?.thumbnail_url ?? ebook.cover_url);

  if (!video) {
    return (
      <figure className="hero-media hero-media-cover">
        <img
          src={resolveAssetUrl(ebook.cover_url)}
          alt={`Couverture de ${ebook.title}`}
          width={900}
          height={1200}
          loading="eager"
          decoding="async"
        />
      </figure>
    );
  }

  if (video.provider === "external_url" && video.embed_url) {
    return (
      <figure className="hero-media hero-media-video">
        <iframe
          className="hero-media-player"
          src={video.embed_url}
          title={`Vidéo de présentation de ${ebook.title}`}
          loading="lazy"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowFullScreen
        />
      </figure>
    );
  }

  if (video.hls_url) {
    return (
      <figure className="hero-media hero-media-video">
        <video
          className="hero-media-player"
          controls
          playsInline
          preload="metadata"
          poster={poster}
          src={resolveAssetUrl(video.hls_url)}
        />
      </figure>
    );
  }

  return (
    <figure className="hero-media hero-media-cover">
      <img
        src={poster}
        alt={`Couverture de ${ebook.title}`}
        width={900}
        height={1200}
        loading="eager"
        decoding="async"
      />
    </figure>
  );
}
