import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createAdmin,
  deleteAdmin,
  fetchAdmins,
  updateAdmin,
} from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import { formatDateTime } from "../lib/format";
import type { AdminListResponse, AdminRead } from "../types/api";

export function AdminsPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [data, setData] = useState<AdminListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"admin" | "super_admin">("admin");
  const [creating, setCreating] = useState(false);

  const loadAdmins = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchAdmins(page, 20, signal);
        setData(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de charger les administrateurs.",
        );
      } finally {
        setLoading(false);
      }
    },
    [page],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadAdmins(controller.signal);
    return () => controller.abort();
  }, [loadAdmins]);

  if (user?.role !== "super_admin") {
    return (
      <div className="alert alert-error">
        Accès réservé au super administrateur.
      </div>
    );
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreating(true);
    setError(null);
    setNotice(null);
    try {
      await createAdmin({
        email: email.trim(),
        password,
        role,
      });
      setEmail("");
      setPassword("");
      setRole("admin");
      setNotice("Administrateur créé.");
      await loadAdmins();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Création impossible.",
      );
    } finally {
      setCreating(false);
    }
  }

  async function handleToggleActive(admin: AdminRead) {
    setError(null);
    setNotice(null);
    try {
      await updateAdmin(admin.id, { is_active: !admin.is_active });
      setNotice(
        admin.is_active
          ? "Administrateur désactivé."
          : "Administrateur activé.",
      );
      await loadAdmins();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Mise à jour impossible.",
      );
    }
  }

  async function handleResetPassword(admin: AdminRead) {
    const nextPassword = window.prompt(
      `Nouveau mot de passe pour ${admin.email} (8 caractères min.) :`,
    );
    if (!nextPassword) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await updateAdmin(admin.id, { password: nextPassword });
      setNotice("Mot de passe réinitialisé.");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Réinitialisation impossible.",
      );
    }
  }

  async function handleDelete(admin: AdminRead) {
    if (!window.confirm(`Supprimer l'administrateur ${admin.email} ?`)) {
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await deleteAdmin(admin.id);
      setNotice("Administrateur supprimé.");
      await loadAdmins();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Suppression impossible.",
      );
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <h1 className="page-title">Administrateurs</h1>
        <button
          type="button"
          className="btn"
          onClick={() => void loadAdmins()}
          disabled={loading}
        >
          Actualiser
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Créer un administrateur</h2>
        <form onSubmit={handleCreate}>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="adm-email">Email</label>
              <input
                id="adm-email"
                className="input"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="adm-pwd">Mot de passe</label>
              <input
                id="adm-pwd"
                className="input"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
          </div>

          <div className="field" style={{ maxWidth: 240 }}>
            <label htmlFor="adm-role">Rôle</label>
            <select
              id="adm-role"
              className="select"
              value={role}
              onChange={(e) =>
                setRole(e.target.value as "admin" | "super_admin")
              }
            >
              <option value="admin">admin</option>
              <option value="super_admin">super_admin</option>
            </select>
          </div>

          <button type="submit" className="btn btn-primary" disabled={creating}>
            {creating ? "Création..." : "Ajouter"}
          </button>
        </form>
      </section>

      <section className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Email</th>
                <th>Rôle</th>
                <th>Statut</th>
                <th>Créé le</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((admin) => (
                <tr key={admin.id}>
                  <td>{admin.email}</td>
                  <td>
                    <span className="badge">{admin.role}</span>
                  </td>
                  <td>
                    <span
                      className={`badge ${admin.is_active ? "badge-ok" : "badge-err"}`}
                    >
                      {admin.is_active ? "Actif" : "Inactif"}
                    </span>
                  </td>
                  <td>{formatDateTime(admin.created_at)}</td>
                  <td>
                    <div className="row">
                      <button
                        type="button"
                        className="btn"
                        disabled={admin.id === user.id}
                        onClick={() => void handleToggleActive(admin)}
                      >
                        {admin.is_active ? "Désactiver" : "Activer"}
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void handleResetPassword(admin)}
                      >
                        Mot de passe
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger"
                        disabled={admin.id === user.id}
                        onClick={() => void handleDelete(admin)}
                      >
                        Supprimer
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={5} className="muted">
                    Aucun administrateur.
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
