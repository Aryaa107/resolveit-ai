import { Moon, Sun, Monitor } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useTheme } from "../theme/ThemeContext";

const NEXT = { light: "dark", dark: "system", system: "light" };
const ICON = { light: Sun, dark: Moon, system: Monitor };

/**
 * Compact light/dark/system toggle for the topbar and login page.
 * Full control lives in Settings → Appearance.
 */
export default function ThemeToggle({ className = "" }) {
  const { preference, setPreference } = useTheme();
  const { t } = useTranslation();
  const Icon = ICON[preference] || Sun;
  const next = NEXT[preference] || "light";

  const label = t("settings.appearance.themeToggle", {
    theme: t(`settings.appearance.${preference}Theme`),
    defaultValue: `${t(`settings.appearance.${preference}Theme`)}`,
  });

  return (
    <button
      type="button"
      className={`theme-toggle ${className}`.trim()}
      onClick={() => setPreference(next)}
      title={label}
      aria-label={label}
    >
      <Icon size={18} />
    </button>
  );
}
