import { useState, useRef, useEffect } from "react";
import { Globe, ChevronDown, Check } from "lucide-react";
import { useTranslation } from "react-i18next";
import { changeLanguage, locales, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE } from "../i18n";
import "./LanguageSelector.css";

function LanguageSelector({ variant = "topbar" }) {
  const { t, i18n } = useTranslation();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef(null);
  const buttonRef = useRef(null);

  // Read from i18n so the trigger label updates immediately after a change.
  const currentLang = SUPPORTED_LANGUAGES.includes(i18n.language)
    ? i18n.language
    : DEFAULT_LANGUAGE;
  const currentLocale = locales.find((l) => l.code === currentLang) || locales[0];

  useEffect(() => {
    function handleClickOutside(event) {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target) &&
        buttonRef.current &&
        !buttonRef.current.contains(event.target)
      ) {
        setIsOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function handleLanguageChange(code) {
    changeLanguage(code);
    setIsOpen(false);
  }

  return (
    <div className={`language-selector lang-variant-${variant}`} ref={dropdownRef}>
      <button
        ref={buttonRef}
        className="language-trigger"
        onClick={() => setIsOpen(!isOpen)}
        aria-label={t("topbar.language")}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
      >
        <Globe size={18} />
        {variant !== "compact" && (
          <>
            <span className="lang-flag">{currentLocale.flag}</span>
            <span className="lang-name">{currentLocale.nativeName}</span>
          </>
        )}
        <ChevronDown size={14} className={isOpen ? "rotated" : ""} />
      </button>

      {isOpen && (
        <ul className="language-dropdown" role="listbox" aria-label={t("topbar.language")}>
          {locales.map((locale) => (
            <li
              key={locale.code}
              role="option"
              aria-selected={locale.code === currentLang}
              aria-label={locale.name}
              className={`language-option ${locale.code === currentLang ? "selected" : ""}`}
              onClick={() => handleLanguageChange(locale.code)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  handleLanguageChange(locale.code);
                }
              }}
              tabIndex={0}
            >
              <span className="lang-flag">{locale.flag}</span>
              <span className="lang-native">{locale.nativeName}</span>
              <span className="lang-english">{locale.name}</span>
              {locale.code === currentLang && <Check size={16} className="check-icon" />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default LanguageSelector;