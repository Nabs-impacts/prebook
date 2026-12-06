import { useState } from "react";
import { resolveAssetUrl } from "../../api/client";
import type { EbookDetail } from "../../types/api";

interface VideoPreviewProps {
  ebook: EbookDetail;
  hint: string;
  playLabel: string;
}

export function VideoPreview({ ebook, hint, playLabel }: VideoPreviewProps) {
  const [activated, setActivated] = useState(false);
  const video = ebook.video;
  const poster = resolveAssetUrl(
    video?.thumbnail_url ?? ebook.cover_url,
  );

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

  if (activated) {
    if (video.provider === "external_url" && video.embed_url) {
      return (
        <figure className="hero-media">
          <iframe
            className="hero-media-player"
            src={video.embed_url}
            title={`Vidéo de présentation de ${ebook.title}`}
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        </figure>
      );
    }
    if (video.hls_url) {
      return (
        <figure className="hero-media">
          <video
            className="hero-media-player"
            controls
            autoPlay
            playsInline
            preload="none"
            poster={poster}
            src={resolveAssetUrl(video.hls_url)}
          />
        </figure>
      );
    }
  }

  return (
    <figure className="hero-media">
      <button
        type="button"
        className="video-poster"
        onClick={() => setActivated(true)}
        aria-label={playLabel}
      >
        <img
          src={poster}
          alt={`Couverture de ${ebook.title}`}
          width={900}
          height={506}
          loading="eager"
          decoding="async"
        />
        <span className="video-play" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="28" height="28">
            <path fill="currentColor" d="M8 5v14l11-7z" />
          </svg>
        </span>
        <span className="video-hint">{hint}</span>
      </button>
    </figure>
  );
}
