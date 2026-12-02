import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError, resolveAssetUrl } from "../api/client";
import {
  attachExternalVideo,
  createAdminEbook,
  createVideoUploadUrl,
  deleteAdminEbook,
  detachVideo,
  fetchAdminEbooks,
  publishAdminEbook,
  refreshVideo,
  unpublishAdminEbook,
  updateAdminEbook,
  uploadAdminEbookCover,
  uploadAdminEbookPdf,
  uploadVideoToDirectUrl,
} from "../api/endpoints";
import { formatDateTime, formatPrice } from "../lib/format";
import type { AdminEbookListResponse, AdminEbookRead } from "../types/api";

export function EbooksPage() {
  const [data, setData] = useState<AdminEbookListResponse | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [price, setPrice] = useState("5000");
  const [saving, setSaving] = useState(false);

  const [videoTargetId, setVideoTargetId] = useState<string | null>(null);
  const [externalUrl, setExternalUrl] = useState("");
  const [videoBusy, setVideoBusy] = useState(false);

  const loadEbooks = useCallback(
    async (targetPage: number, signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchAdminEbooks(targetPage, 20, signal);
        setData(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les ebooks.",
        );
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadEbooks(page, controller.signal);
    return () => controller.abort();
  }, [loadEbooks, page]);

  function resetForm() {
    setEditingId(null);
    setTitle("");
    setSummary("");
    setDescription("");
    setPrice("5000");
  }

  function startEdit(ebook: AdminEbookRead) {
    setEditingId(ebook.id);
    setTitle(ebook.title);
    setSummary(ebook.summary);
    setDescription(ebook.description);
    setPrice(String(ebook.price));
    setNotice(null);
    setError(null);
  }

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    const parsedPrice = Number.parseInt(price, 10);
    if (Number.isNaN(parsedPrice) || parsedPrice < 0) {
      setError("Le prix doit être un entier positif.");
      setSaving(false);
      return;
    }

    try {
      if (editingId) {
        await updateAdminEbook(editingId, {
          title: title.trim(),
          summary: summary.trim(),
          description: description.trim(),
          price: parsedPrice,
        });
        setNotice("Ebook mis à jour.");
      } else {
        await createAdminEbook({
          title: title.trim(),
          summary: summary.trim() || null,
          description: description.trim(),
          price: parsedPrice,
        });
        setNotice("Ebook créé.");
      }
      resetForm();
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Enregistrement impossible.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleFileUpload(
    ebookId: string,
    kind: "pdf" | "cover",
    event: ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      if (kind === "pdf") {
        await uploadAdminEbookPdf(ebookId, file);
        setNotice("PDF envoyé.");
      } else {
        await uploadAdminEbookCover(ebookId, file);
        setNotice("Couverture envoyée.");
      }
      await loadEbooks(page);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Échec de l'envoi.");
    }
  }

  async function handlePublishToggle(ebook: AdminEbookRead) {
    setError(null);
    setNotice(null);
    try {
      if (ebook.is_published) {
        await unpublishAdminEbook(ebook.id);
        setNotice("Ebook dépublié.");
      } else {
        await publishAdminEbook(ebook.id);
        setNotice("Ebook publié.");
      }
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Changement de statut refusé.",
      );
    }
  }

  async function handleDelete(ebookId: string) {
    if (!window.confirm("Supprimer cet ebook ?")) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await deleteAdminEbook(ebookId);
      setNotice("Ebook supprimé.");
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Suppression impossible.",
      );
    }
  }

  async function handleAttachExternal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!videoTargetId) {
      return;
    }
    setVideoBusy(true);
    setError(null);
    setNotice(null);
    try {
      const video = await attachExternalVideo(videoTargetId, {
        url: externalUrl.trim(),
      });
      setNotice(`Vidéo externe attachée (${video.status}).`);
      setExternalUrl("");
      setVideoTargetId(null);
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Impossible d'attacher la vidéo.",
      );
    } finally {
      setVideoBusy(false);
    }
  }

  async function handleVideoUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !videoTargetId) {
      return;
    }
    setVideoBusy(true);
    setError(null);
    setNotice(null);
    try {
      const ticket = await createVideoUploadUrl(videoTargetId);
      await uploadVideoToDirectUrl(ticket.upload_url, file);
      const synced = await refreshVideo(ticket.video_id);
      setNotice(`Vidéo envoyée (statut : ${synced.status}).`);
      setVideoTargetId(null);
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : "Échec de l'envoi vidéo.",
      );
    } finally {
      setVideoBusy(false);
    }
  }

  async function handleRefreshVideo(videoId: string) {
    setError(null);
    setNotice(null);
    try {
      const video = await refreshVideo(videoId);
      setNotice(`Statut vidéo actualisé : ${video.status}.`);
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Actualisation impossible.",
      );
    }
  }

  async function handleDetachVideo(ebookId: string) {
    setError(null);
    setNotice(null);
    try {
      await detachVideo(ebookId);
      setNotice("Vidéo détachée.");
      await loadEbooks(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Détachement impossible.",
      );
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <h1 className="page-title">Ebooks & Vidéos</h1>
        <button
          type="button"
          className="btn"
          onClick={() => void loadEbooks(page)}
          disabled={loading}
        >
          Actualiser
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card">
        <div className="page-header" style={{ marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>
            {editingId ? "Modifier l'ebook" : "Nouvel ebook"}
          </h2>
          {editingId && (
            <button type="button" className="btn" onClick={resetForm}>
              Annuler l'édition
            </button>
          )}
        </div>

        <form onSubmit={handleSave}>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="eb-title">Titre</label>
              <input
                id="eb-title"
                className="input"
                type="text"
                required
                maxLength={255}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="eb-price">Prix (XOF)</label>
              <input
                id="eb-price"
                className="input"
                type="number"
                min={0}
                required
                value={price}
                onChange={(e) => setPrice(e.target.value)}
              />
            </div>
          </div>

          <div className="field">
            <label htmlFor="eb-summary">Résumé court</label>
            <input
              id="eb-summary"
              className="input"
              type="text"
              maxLength={500}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="eb-desc">Description complète</label>
            <textarea
              id="eb-desc"
              className="textarea"
              rows={4}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving
              ? "Enregistrement..."
              : editingId
                ? "Mettre à jour"
                : "Créer l'ebook"}
          </button>
        </form>
      </section>

      {videoTargetId && (
        <section className="card">
          <div className="page-header" style={{ marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Configurer la vidéo d'aperçu</h2>
            <button
              type="button"
              className="btn"
              onClick={() => setVideoTargetId(null)}
            >
              Fermer
            </button>
          </div>

          <div className="grid-2">
            <form onSubmit={handleAttachExternal}>
              <div className="field">
                <label htmlFor="vid-url">URL YouTube ou Vimeo (HTTPS)</label>
                <input
                  id="vid-url"
                  className="input"
                  type="url"
                  required
                  value={externalUrl}
                  onChange={(e) => setExternalUrl(e.target.value)}
                  placeholder="https://www.youtube.com/watch?v=..."
                />
              </div>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={videoBusy}
              >
                Attacher vidéo externe
              </button>
            </form>

            <div className="field">
              <label htmlFor="vid-file">
                Ou upload direct Cloudflare Stream
              </label>
              <input
                id="vid-file"
                type="file"
                accept="video/*"
                disabled={videoBusy}
                onChange={(e) => void handleVideoUpload(e)}
              />
            </div>
          </div>
        </section>
      )}

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Ebook</th>
                <th>Prix</th>
                <th>Fichiers</th>
                <th>Statut</th>
                <th>Créé le</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((ebook) => (
                <tr key={ebook.id}>
                  <td>
                    <div className="row" style={{ flexWrap: "nowrap" }}>
                      {ebook.cover_url && (
                        <img
                          src={resolveAssetUrl(ebook.cover_url)}
                          alt={ebook.title}
                          className="cover-thumb"
                        />
                      )}
                      <div>
                        <strong>{ebook.title}</strong>
                        <div className="muted">
                          <code>{ebook.slug}</code>
                        </div>
                      </div>
                    </div>
                  </td>
                  <td>{formatPrice(ebook.price)}</td>
                  <td>
                    <div className="stack" style={{ gap: 6 }}>
                      <div>
                        <span
                          className={`badge ${ebook.has_pdf ? "badge-ok" : "badge-warn"}`}
                        >
                          {ebook.has_pdf ? "PDF prêt" : "Sans PDF"}
                        </span>{" "}
                        <span
                          className={`badge ${ebook.cover_url ? "badge-ok" : "badge-warn"}`}
                        >
                          {ebook.cover_url ? "Couverture OK" : "Sans couverture"}
                        </span>
                      </div>
                      <div className="row">
                        <label className="btn">
                          PDF
                          <input
                            type="file"
                            accept="application/pdf"
                            hidden
                            onChange={(e) =>
                              void handleFileUpload(ebook.id, "pdf", e)
                            }
                          />
                        </label>
                        <label className="btn">
                          Couverture
                          <input
                            type="file"
                            accept="image/png,image/jpeg,image/webp"
                            hidden
                            onChange={(e) =>
                              void handleFileUpload(ebook.id, "cover", e)
                            }
                          />
                        </label>
                      </div>
                    </div>
                  </td>
                  <td>
                    <span
                      className={`badge ${ebook.is_published ? "badge-ok" : "badge-warn"}`}
                    >
                      {ebook.is_published ? "Publié" : "Brouillon"}
                    </span>
                    {ebook.deleted_at && (
                      <div className="badge badge-err" style={{ marginTop: 4 }}>
                        Supprimé
                      </div>
                    )}
                  </td>
                  <td>{formatDateTime(ebook.created_at)}</td>
                  <td>
                    <div className="row">
                      <button
                        type="button"
                        className="btn"
                        onClick={() => startEdit(ebook)}
                      >
                        Modifier
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void handlePublishToggle(ebook)}
                      >
                        {ebook.is_published ? "Dépublier" : "Publier"}
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => setVideoTargetId(ebook.id)}
                      >
                        Vidéo
                      </button>
                      {ebook.preview_video_id && (
                        <>
                          <button
                            type="button"
                            className="btn"
                            onClick={() =>
                              void handleRefreshVideo(ebook.preview_video_id!)
                            }
                          >
                            Sync vidéo
                          </button>
                          <button
                            type="button"
                            className="btn"
                            onClick={() => void handleDetachVideo(ebook.id)}
                          >
                            Retirer vidéo
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={() => void handleDelete(ebook.id)}
                      >
                        Supprimer
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={6} className="muted">
                    Aucun ebook enregistré.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && data.pages > 1 && (
          <div className="row" style={{ justifyContent: "space-between", marginTop: 12 }}>
            <button
              type="button"
              className="btn"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Précédent
            </button>
            <span className="muted">
              Page {data.page} / {data.pages}
            </span>
            <button
              type="button"
              className="btn"
              disabled={page >= data.pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
