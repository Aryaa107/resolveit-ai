import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ShieldCheck, Mail, Lock, Eye, EyeOff,
  ArrowRight, Loader2, Sparkles, AlertCircle, Globe
} from "lucide-react";

import api from "../services/api";
import LanguageSelector from "../components/LanguageSelector";
import ThemeToggle from "../components/ThemeToggle";
import { changeLanguage } from "../i18n";
import "../styles/Login.css";

export default function Login() {
  const { t, i18n } = useTranslation();
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const languages = [
    { code: 'en', name: 'English', flag: '🇺🇸' },
    { code: 'hi', name: 'हिन्दी', flag: '🇮🇳' },
    { code: 'mr', name: 'मराठी', flag: '🇮🇳' }
  ];

  async function handleSubmit(e) {
    e.preventDefault();

    setLoading(true);
    setError("");

    try {
      const loginResponse = await api.post("/auth/login", {
        email,
        password,
      });

      const { access_token, refresh_token, user } = loginResponse.data;

      if (!access_token || !user) {
        throw new Error("Login response did not contain required data.");
      }

      sessionStorage.setItem("access_token", access_token);
      sessionStorage.setItem("refresh_token", refresh_token);
      sessionStorage.setItem("user", JSON.stringify(user));
      navigate("/dashboard");
    } catch (err) {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      sessionStorage.removeItem("user");

      let message = t("auth.loginFailed");
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (typeof detail === "object") {
          message = detail.detail || JSON.stringify(detail);
        } else {
          message = detail;
        }
      } else if (err.userMessage) {
        message = err.userMessage;
      } else if (err.message) {
        message = err.message;
      }

      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-visual">
        <div className="brand">
          <div className="brand-icon"><ShieldCheck size={25} /></div>
          <span>ResolveIT<span className="brand-ai"> AI</span></span>
        </div>

        <div className="visual-content">
          <div className="visual-tag">
            <Sparkles size={12} /> {t("dashboard.aiPoweredServiceDesk")}
          </div>

          <h1>
            {t("dashboard.heroTitle")}<br />
            <em>{t("dashboard.heroSubtitle")}</em>
          </h1>

          <p>
            {t("dashboard.heroDescription")}
          </p>

          <div className="visual-card">
            <div className="visual-card-icon"><ShieldCheck size={22} /></div>
            <div>
              <strong>{t("dashboard.aiPoweredServiceDesk")}</strong>
              <span>{t("auth.subtitle")}</span>
            </div>
            <div className="live-indicator">LIVE</div>
          </div>
        </div>

        <div className="visual-footer">
          <span>© 2026 ResolveIT AI</span>
          <span>{t("auth.secureAccess")}</span>
        </div>

        <div className="login-language-selector">
          <select
            value={i18n.language}
            onChange={(e) => changeLanguage(e.target.value)}
            className="language-select"
            aria-label={t("topbar.language")}
          >
            <option value="en">🇬🇧 English</option>
            <option value="hi">🇮🇳 हिन्दी</option>
            <option value="mr">🇮🇳 मराठी</option>
          </select>
          <ThemeToggle className="theme-toggle" />
        </div>
      </section>

      <section className="login-panel">
        <div className="login-container">
          <div className="mobile-brand">
            <div className="brand-icon"><ShieldCheck size={23} /></div>
            <span>ResolveIT<span className="brand-ai"> AI</span></span>
          </div>

          <div className="welcome-label">{t("auth.welcomeBack")}</div>
          <h2>{t("auth.signIn")}</h2>
          <p className="login-subtitle">
            {t("auth.subtitle")}
          </p>

          <form onSubmit={handleSubmit}>
            <label htmlFor="email">{t("auth.emailLabel")}</label>

            <div className="input-wrapper">
              <Mail size={18} />
              <input
                id="email"
                type="email"
                placeholder={t("auth.emailPlaceholder")}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="password-heading">
              <label htmlFor="password">{t("auth.passwordLabel")}</label>
            </div>

            <div className="input-wrapper">
              <Lock size={18} />
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                placeholder={t("auth.passwordPlaceholder")}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? t("auth.hidePassword") : t("auth.showPassword")}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            {error && <div className="login-message error-message">{error}</div>}

            <button
              type="submit"
              className="login-button"
              disabled={loading}
            >
              {loading ? (
                <> {t("auth.signingIn")} <Loader2 className="spinner" size={18} /></>
              ) : (
                <> {t("auth.signInButton")} <ArrowRight size={18} /></>
              )}
            </button>
          </form>

          <div className="security-note">
            <ShieldCheck size={16} />
            {t("auth.secureAccess")}
          </div>

          <p className="login-help">
            {t("auth.needHelp")}
          </p>
        </div>
      </section>
    </main>
  );
}