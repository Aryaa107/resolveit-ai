/* global localStorage, document, window, matchMedia */

/**
 * Theme persistence helpers shared by React and the pre-paint script in
 * index.html. Keeping the storage key and resolution rules in one place
 * guarantees the boot script and the app agree on the same theme.
 */

export const THEME_STORAGE_KEY = "resolveit.theme";

export const THEMES = ["light", "dark", "system"];

export const DEFAULT_THEME = "light";

export function isValidTheme(value) {
  return THEMES.includes(value);
}

/** Read the stored preference, falling back to the default. */
export function getStoredTheme() {
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY);
    return isValidTheme(stored) ? stored : DEFAULT_THEME;
  } catch {
    return DEFAULT_THEME;
  }
}

export function storeTheme(theme) {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    /* storage may be unavailable (private mode) — theme still applies for the session */
  }
}

export function getSystemTheme() {
  if (typeof window === "undefined" || !window.matchMedia) return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/** Resolve a preference ("light" | "dark" | "system") into the applied theme. */
export function resolveTheme(preference, knownSystemTheme) {
  if (preference === "system") return knownSystemTheme || getSystemTheme();
  return isValidTheme(preference) ? preference : DEFAULT_THEME;
}

/** Apply the resolved theme to <html> so both React and plain CSS see it. */
export function applyTheme(preference) {
  const resolved = resolveTheme(preference);
  const root = document.documentElement;
  root.setAttribute("data-theme", resolved);
  root.setAttribute("data-theme-preference", preference);
  root.style.colorScheme = resolved;
  return resolved;
}
