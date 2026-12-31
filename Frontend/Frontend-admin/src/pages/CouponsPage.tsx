import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createAdminCoupon,
  deleteAdminCoupon,
  fetchAdminCoupons,
  fetchAdminEbooks,
  updateAdminCoupon,
} from "../api/endpoints";
import { formatDateTime, formatPrice } from "../lib/format";
import type {
  AdminCouponRead,
  AdminEbookRead,
  CouponCreate,
  CouponListResponse,
  CouponType,
} from "../types/api";

function toDatetimeLocal(iso: string | null): string {
  if (!iso) {
    return "";
  }
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function fromDatetimeLocal(value: string): string | null {
  if (!value) {
    return null;
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  return date.toISOString();
}

function couponValueLabel(coupon: AdminCouponRead): string {
  return coupon.type === "percent"
    ? `${coupon.value} %`
    : formatPrice(coupon.value);
}

export function CouponsPage() {
  const [data, setData] = useState<CouponListResponse | null>(null);
  const [page, setPage] = useState(1);
  const [ebooks, setEbooks] = useState<AdminEbookRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [type, setType] = useState<CouponType>("percent");
  const [value, setValue] = useState("10");
  const [ebookId, setEbookId] = useState("");
  const [maxUses, setMaxUses] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [isActive, setIsActive] = useState(true);

  const loadCoupons = useCallback(
    async (targetPage: number, signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchAdminCoupons(targetPage, 20, signal);
        setData(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les coupons.",
        );
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadCoupons(page, controller.signal);
    return () => controller.abort();
  }, [loadCoupons, page]);

  useEffect(() => {
    const controller = new AbortController();
    fetchAdminEbooks(1, 100, controller.signal)
      .then((res) => setEbooks(res.items))
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  function resetForm() {
    setEditingId(null);
    setCode("");
    setType("percent");
    setValue("10");
    setEbookId("");
    setMaxUses("");
    setStartsAt("");
    setExpiresAt("");
    setIsActive(true);
  }

  function startEdit(coupon: AdminCouponRead) {
    setEditingId(coupon.id);
    setCode(coupon.code);
    setType(coupon.type);
    setValue(String(coupon.value));
    setEbookId(coupon.ebook_id ?? "");
    setMaxUses(coupon.max_uses !== null ? String(coupon.max_uses) : "");
    setStartsAt(toDatetimeLocal(coupon.starts_at));
    setExpiresAt(toDatetimeLocal(coupon.expires_at));
    setIsActive(coupon.is_active);
    setError(null);
    setNotice(null);
  }

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);

    const trimmedCode = code.trim();
    const parsedValue = Number.parseInt(value, 10);
    if (!trimmedCode) {
      setError("Le code promo est obligatoire.");
      return;
    }
    if (Number.isNaN(parsedValue) || parsedValue < 1) {
      setError("La valeur de réduction doit être un entier positif.");
      return;
    }
    if (type === "percent" && parsedValue > 100) {
      setError("Le pourcentage doit être compris entre 1 et 100.");
      return;
    }
    let parsedMaxUses: number | null = null;
    if (maxUses.trim()) {
      parsedMaxUses = Number.parseInt(maxUses, 10);
      if (Number.isNaN(parsedMaxUses) || parsedMaxUses < 1) {
        setError("Le nombre d'utilisations doit être un entier positif.");
        return;
      }
    }

    const payload: CouponCreate = {
      code: trimmedCode,
      type,
      value: parsedValue,
      ebook_id: ebookId || null,
      max_uses: parsedMaxUses,
      starts_at: fromDatetimeLocal(startsAt),
      expires_at: fromDatetimeLocal(expiresAt),
      is_active: isActive,
    };

    setSaving(true);
    try {
      if (editingId) {
        await updateAdminCoupon(editingId, payload);
        setNotice("Coupon mis à jour.");
      } else {
        await createAdminCoupon(payload);
        setNotice("Coupon créé.");
      }
      resetForm();
      await loadCoupons(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Enregistrement impossible.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleActive(coupon: AdminCouponRead) {
    setError(null);
    setNotice(null);
    try {
      await updateAdminCoupon(coupon.id, { is_active: !coupon.is_active });
      setNotice(coupon.is_active ? "Coupon désactivé." : "Coupon activé.");
      await loadCoupons(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Action impossible.",
      );
    }
  }

  async function handleDelete(couponId: string) {
    if (
      !window.confirm(
        "Supprimer ce coupon ? S'il a déjà été utilisé, il sera seulement désactivé.",
      )
    ) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await deleteAdminCoupon(couponId);
      setNotice("Coupon supprimé ou désactivé.");
      await loadCoupons(page);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Suppression impossible.",
      );
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <h1 className="page-title">Coupons</h1>
        <button
          type="button"
          className="btn"
          onClick={() => void loadCoupons(page)}
          disabled={loading}
        >
          Actualiser
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>
          {editingId ? "Modifier le coupon" : "Nouveau coupon"}
        </h2>
        <form onSubmit={handleSave}>
          <div className="row">
            <div className="field">
              <label htmlFor="coupon-code">Code promo</label>
              <input
                id="coupon-code"
                className="input"
                type="text"
                required
                maxLength={64}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="PROMO10"
              />
            </div>
            <div className="field">
              <label htmlFor="coupon-type">Type</label>
              <select
                id="coupon-type"
                className="select"
                value={type}
                onChange={(e) => setType(e.target.value as CouponType)}
              >
                <option value="percent">Pourcentage</option>
                <option value="fixed">Montant fixe</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="coupon-value">
                {type === "percent" ? "Pourcentage (%)" : "Montant (FCFA)"}
              </label>
              <input
                id="coupon-value"
                className="input"
                type="number"
                min={1}
                max={type === "percent" ? 100 : undefined}
                required
                value={value}
                onChange={(e) => setValue(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="coupon-ebook">Ebook (optionnel)</label>
              <select
                id="coupon-ebook"
                className="select"
                value={ebookId}
                onChange={(e) => setEbookId(e.target.value)}
              >
                <option value="">Tous les ebooks</option>
                {ebooks.map((ebook) => (
                  <option key={ebook.id} value={ebook.id}>
                    {ebook.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="row">
            <div className="field">
              <label htmlFor="coupon-max-uses">Utilisations max (optionnel)</label>
              <input
                id="coupon-max-uses"
                className="input"
                type="number"
                min={1}
                value={maxUses}
                onChange={(e) => setMaxUses(e.target.value)}
                placeholder="Illimité"
              />
            </div>
            <div className="field">
              <label htmlFor="coupon-starts-at">Début (optionnel)</label>
              <input
                id="coupon-starts-at"
                className="input"
                type="datetime-local"
                value={startsAt}
                onChange={(e) => setStartsAt(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="coupon-expires-at">Fin (optionnel)</label>
              <input
                id="coupon-expires-at"
                className="input"
                type="datetime-local"
                value={expiresAt}
                onChange={(e) => setExpiresAt(e.target.value)}
              />
            </div>
            <label className="row" style={{ alignItems: "center", gap: 8 }}>
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
              />
              Actif
            </label>
          </div>

          <div className="row">
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving
                ? "Enregistrement..."
                : editingId
                  ? "Enregistrer"
                  : "Créer le coupon"}
            </button>
            {editingId && (
              <button type="button" className="btn" onClick={resetForm}>
                Annuler
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Réduction</th>
                <th>Ebook</th>
                <th>Utilisations</th>
                <th>Période</th>
                <th>Statut</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((coupon) => (
                <tr key={coupon.id}>
                  <td>
                    <code>{coupon.code}</code>
                  </td>
                  <td>{couponValueLabel(coupon)}</td>
                  <td>{coupon.ebook_title ?? "Tous"}</td>
                  <td>
                    {coupon.uses_count} /{" "}
                    {coupon.max_uses !== null ? coupon.max_uses : "∞"}
                  </td>
                  <td>
                    {coupon.starts_at || coupon.expires_at ? (
                      <>
                        {coupon.starts_at
                          ? formatDateTime(coupon.starts_at)
                          : "—"}{" "}
                        →{" "}
                        {coupon.expires_at
                          ? formatDateTime(coupon.expires_at)
                          : "—"}
                      </>
                    ) : (
                      "Toujours"
                    )}
                  </td>
                  <td>
                    <span
                      className={`badge ${coupon.is_active ? "badge-ok" : "badge-warn"}`}
                    >
                      {coupon.is_active ? "Actif" : "Inactif"}
                    </span>
                  </td>
                  <td>
                    <div className="row">
                      <button
                        type="button"
                        className="btn"
                        onClick={() => startEdit(coupon)}
                      >
                        Modifier
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void handleToggleActive(coupon)}
                      >
                        {coupon.is_active ? "Désactiver" : "Activer"}
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={() => void handleDelete(coupon.id)}
                      >
                        Supprimer
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted">
                    Aucun coupon pour le moment.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && data.pages > 1 && (
          <div
            className="row"
            style={{ justifyContent: "space-between", marginTop: 12 }}
          >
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
