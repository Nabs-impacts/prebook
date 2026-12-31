import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function AdminLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();

  return (
    <div className="admin-shell">
      <aside className="sidebar">
        <div>
          <div className="brand">
            <img className="brand-logo" src="/favicon.svg" alt="" />
            <span>Prebook Admin</span>
          </div>
          <nav className="nav-list">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Statistiques
            </NavLink>
            <NavLink
              to="/ebooks"
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Ebooks & Vidéos
            </NavLink>
            <NavLink
              to="/orders"
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Commandes & DRM
            </NavLink>
            <NavLink
              to="/coupons"
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Coupons
            </NavLink>
            <NavLink
              to="/reviews"
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Avis
            </NavLink>
            <NavLink
              to="/settings"
              className={({ isActive }) =>
                `nav-item${isActive ? " active" : ""}`
              }
            >
              Réglages
            </NavLink>
            {user?.role === "super_admin" && (
              <NavLink
                to="/admins"
                className={({ isActive }) =>
                  `nav-item${isActive ? " active" : ""}`
                }
              >
                Administrateurs
              </NavLink>
            )}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div>
            <div style={{ fontWeight: 600, wordBreak: "break-word" }}>
              {user?.email}
            </div>
            <div className="muted">{user?.role}</div>
          </div>
          <button
            type="button"
            className="btn"
            onClick={() => void logout()}
          >
            Déconnexion
          </button>
        </div>
      </aside>

      <main className="main-area">{children}</main>
    </div>
  );
}
