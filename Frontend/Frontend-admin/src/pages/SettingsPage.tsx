import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { fetchAdminSettings, updateAdminSettings } from "../api/endpoints";
import type { SiteSettings } from "../types/api";

export function SettingsPage() {
  const [settings, setSettings] = useState<SiteSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchAdminSettings(controller.signal)
      .then((data) => setSettings(data))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les réglages.",
        );
      })
      .finally(() => setLoading(false));

    return () => controller.abort();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!settings) {
      return;
    }
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const updated = await updateAdminSettings(settings);
      setSettings(updated);
      setSuccess("Réglages enregistrés.");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Impossible d'enregistrer les réglages.",
      );
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="muted">Chargement...</p>;
  }

  if (!settings) {
    return <div className="alert alert-error">{error ?? "Erreur."}</div>;
  }

  return (
    <div className="stack">
      <h1 className="page-title">Réglages du site</h1>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <section className="card" style={{ maxWidth: 620 }}>
        <form onSubmit={handleSubmit}>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={settings.payments_enabled}
              onChange={(e) =>
                setSettings({ ...settings, payments_enabled: e.target.checked })
              }
            />
            Activer les paiements
          </label>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={settings.show_reviews_count}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  show_reviews_count: e.target.checked,
                })
              }
            />
            Afficher le nombre d'avis
          </label>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={settings.show_purchases_count}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  show_purchases_count: e.target.checked,
                })
              }
            />
            Afficher le nombre d'achats
          </label>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={settings.maintenance_mode}
              onChange={(e) =>
                setSettings({ ...settings, maintenance_mode: e.target.checked })
              }
            />
            Mode maintenance
          </label>

          <div className="field">
            <label htmlFor="maintenance-msg">Message de maintenance</label>
            <textarea
              id="maintenance-msg"
              className="textarea"
              rows={3}
              value={settings.maintenance_message}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  maintenance_message: e.target.value,
                })
              }
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={saving}
          >
            {saving ? "Enregistrement..." : "Enregistrer"}
          </button>
        </form>
      </section>
    </div>
  );
}
