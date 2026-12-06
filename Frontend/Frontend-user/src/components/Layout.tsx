import { useEffect, useState, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { subscribeMaintenance } from "../api/client";
import { fetchPublicSettings, trackPageView } from "../api/endpoints";
import { DEFAULT_SETTINGS, SettingsContext } from "../context/SettingsContext";
import type { SiteSettings } from "../types/api";
import { SimpleHeader } from "./SimpleHeader";

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const location = useLocation();
  const [settings, setSettings] = useState<SiteSettings>(DEFAULT_SETTINGS);
  const [maintenanceOverride, setMaintenanceOverride] = useState<string | null>(
    null,
  );

  useEffect(() => {
    const controller = new AbortController();
    fetchPublicSettings(controller.signal)
      .then((data) => {
        setSettings(data);
        if (!data.maintenance_mode) {
          setMaintenanceOverride(null);
        }
      })
      .catch(() => {});
    return () => controller.abort();
  }, [location.pathname]);

  useEffect(() => {
    return subscribeMaintenance((message) => {
      setMaintenanceOverride(message);
    });
  }, []);

  useEffect(() => {
    void trackPageView({
      path: location.pathname || "/",
      referrer: document.referrer || null,
    });
  }, [location.pathname]);

  const inMaintenance =
    settings.maintenance_mode || maintenanceOverride !== null;
  const maintenanceMessage =
    maintenanceOverride ?? settings.maintenance_message;
  const isSalesRoute =
    location.pathname === "/" || location.pathname.startsWith("/ebooks/");

  return (
    <SettingsContext.Provider value={settings}>
      {inMaintenance ? (
        <>
          <SimpleHeader />
          <main className="main-content">
            <div className="container">
              <section className="card">
                <h1 className="title-xl">Maintenance en cours</h1>
                <p className="muted">{maintenanceMessage}</p>
              </section>
            </div>
          </main>
        </>
      ) : isSalesRoute ? (
        children
      ) : (
        <>
          <SimpleHeader />
          <main className="main-content">
            <div className="container">{children}</div>
          </main>
        </>
      )}
    </SettingsContext.Provider>
  );
}
