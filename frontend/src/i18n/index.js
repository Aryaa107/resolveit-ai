import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import hi from "./locales/hi.json";
import mr from "./locales/mr.json";

/**
 * Language policy
 * ───────────────
 * • English is the default for every new user / fresh browser session.
 * • The browser/OS language is intentionally ignored — we never auto-select
 *   Hindi or Marathi just because the device is set to one of them.
 * • Only an explicit, valid choice the user made earlier is restored.
 */
export const SUPPORTED_LANGUAGES = ["en", "hi", "mr"];
export const DEFAULT_LANGUAGE = "en";
const LANGUAGE_STORAGE_KEY = "language";

export function resolveInitialLanguage() {
  try {
    const saved = localStorage.getItem(LANGUAGE_STORAGE_KEY);
    if (saved && SUPPORTED_LANGUAGES.includes(saved)) {
      return saved;
    }
  } catch {
    /* storage unavailable — fall through to the default */
  }
  return DEFAULT_LANGUAGE;
}

const initialLanguage = resolveInitialLanguage();

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    hi: { translation: hi },
    mr: { translation: mr },
  },
  lng: initialLanguage,
  fallbackLng: DEFAULT_LANGUAGE,
  supportedLngs: SUPPORTED_LANGUAGES,
  // Never detect from navigator.language / OS settings.
  detection: undefined,
  interpolation: {
    escapeValue: false,
  },
  react: {
    useSuspense: false,
  },
  returnNull: false,
});

// Keep <html lang> in sync for accessibility and correct font shaping.
if (typeof document !== "undefined") {
  document.documentElement.setAttribute("lang", initialLanguage);
}

i18n.on("languageChanged", (lng) => {
  if (typeof document !== "undefined") {
    document.documentElement.setAttribute("lang", lng);
  }
});

export const changeLanguage = (lng) => {
  const next = SUPPORTED_LANGUAGES.includes(lng) ? lng : DEFAULT_LANGUAGE;
  i18n.changeLanguage(next);
  try {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, next);
  } catch {
    /* ignore storage failures */
  }
};

export const getCurrentLanguage = () => {
  const current = i18n.language;
  return SUPPORTED_LANGUAGES.includes(current) ? current : DEFAULT_LANGUAGE;
};

export const locales = [
  { code: "en", name: "English", flag: "🇬🇧", nativeName: "English" },
  { code: "hi", name: "Hindi", flag: "🇮🇳", nativeName: "हिन्दी" },
  { code: "mr", name: "Marathi", flag: "🇮🇳", nativeName: "मराठी" },
];

export default i18n;
