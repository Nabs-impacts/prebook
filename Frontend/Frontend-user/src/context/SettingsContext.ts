import { createContext, useContext } from "react";
import type { SiteSettings } from "../types/api";

export const DEFAULT_SETTINGS: SiteSettings = {
  maintenance_mode: false,
  maintenance_message:
    "Le site est actuellement en maintenance. Merci de revenir plus tard.",
  show_reviews_count: true,
  show_purchases_count: true,
  payments_enabled: true,
};

export const SettingsContext = createContext<SiteSettings>(DEFAULT_SETTINGS);

export function useSiteSettings(): SiteSettings {
  return useContext(SettingsContext);
}
