import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

import {
  applyTheme,
  getStoredTheme,
  getSystemTheme,
  resolveTheme,
  storeTheme,
} from "./themeStorage";

const ThemeContext = createContext(null);

/**
 * Application-wide theme provider.
 *
 * preference: "light" | "dark" | "system"  (what the user picked)
 * theme:      "light" | "dark"              (what is actually applied)
 */
export function ThemeProvider({ children }) {
  const [preference, setPreferenceState] = useState(() => getStoredTheme());
  const [systemTheme, setSystemTheme] = useState(() => getSystemTheme());
  const preferenceRef = useRef(preference);

  // Keep the ref in sync after render so the media-query listener (set up once)
  // always sees the latest preference without re-subscribing.
  useEffect(() => {
    preferenceRef.current = preference;
  }, [preference]);

  // Keep "system" live: react to OS theme changes while that mode is selected.
  useEffect(() => {
    if (!window.matchMedia) return undefined;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => {
      setSystemTheme(media.matches ? "dark" : "light");
      if (preferenceRef.current === "system") {
        applyTheme("system");
      }
    };

    if (media.addEventListener) {
      media.addEventListener("change", onChange);
      return () => media.removeEventListener("change", onChange);
    }
    // Older Safari
    media.addListener(onChange);
    return () => media.removeListener(onChange);
  }, []);

  // Apply on every preference / system change.
  useEffect(() => {
    applyTheme(preference);
  }, [preference, systemTheme]);

  const setPreference = useCallback((next) => {
    setPreferenceState(next);
    storeTheme(next);
    applyTheme(next);
  }, []);

  const theme = useMemo(
    () => resolveTheme(preference, systemTheme),
    [preference, systemTheme]
  );

  const value = useMemo(
    () => ({ preference, theme, setPreference }),
    [preference, theme, setPreference]
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return ctx;
}
