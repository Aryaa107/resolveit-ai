import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft,
  User,
  Bell,
  Shield,
  Palette,
  CheckCircle2,
  Globe,
  Lock,
  Eye,
  EyeOff,
  Loader2,
  AlertCircle,
  Sun,
  Moon,
  Monitor,
} from "lucide-react";

import api from "../services/api";
import LanguageSelector from "../components/LanguageSelector";
import { useTheme } from "../theme/ThemeContext";
import "./Settings.css";

const NOTIFICATION_PREFS_KEY = "resolveit.notificationPrefs";

const DEFAULT_NOTIFICATION_PREFS = {
  emailNotifications: true,
  inAppNotifications: true,
  assignmentAlerts: true,
  statusChanges: false,
};

const THEME_OPTIONS = [
  { value: "light", icon: Sun, titleKey: "settings.appearance.lightTheme", descKey: "settings.appearance.lightThemeDesc" },
  { value: "dark", icon: Moon, titleKey: "settings.appearance.darkTheme", descKey: "settings.appearance.darkThemeDesc" },
  { value: "system", icon: Monitor, titleKey: "settings.appearance.systemTheme", descKey: "settings.appearance.systemThemeDesc" },
];

function readNotificationPrefs() {
  try {
    const raw = localStorage.getItem(NOTIFICATION_PREFS_KEY);
    if (!raw) return { ...DEFAULT_NOTIFICATION_PREFS };
    const parsed = JSON.parse(raw);
    return { ...DEFAULT_NOTIFICATION_PREFS, ...parsed };
  } catch {
    return { ...DEFAULT_NOTIFICATION_PREFS };
  }
}

function normalizeStoredUser(user) {
  return {
    id: user?.id ?? null,
    name: user?.name || "",
    email: user?.email || "",
    role: user?.role || "employee",
  };
}

export default function Settings() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { preference, setPreference } = useTheme();

  const [user, setUser] = useState(() =>
    normalizeStoredUser(JSON.parse(sessionStorage.getItem("user") || "{}"))
  );
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState("");
  const [profileSuccess, setProfileSuccess] = useState("");
  const [profileForm, setProfileForm] = useState({ name: "", email: "" });
  const [savingProfile, setSavingProfile] = useState(false);

  const [notificationPrefs, setNotificationPrefs] = useState(readNotificationPrefs);
  const [notificationSaved, setNotificationSaved] = useState(false);

  const [themeSaved, setThemeSaved] = useState(false);

  const [showChangePassword, setShowChangePassword] = useState(false);
  const [passwordForm, setPasswordForm] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [passwordError, setPasswordError] = useState("");
  const [passwordSuccess, setPasswordSuccess] = useState("");

  // Load the canonical profile from the backend (never trust cached data).
  useEffect(() => {
    let active = true;

    async function loadProfile() {
      setProfileLoading(true);
      setProfileError("");
      try {
        const res = await api.get("/auth/me");
        if (!active) return;
        const fresh = normalizeStoredUser(res.data);
        setUser(fresh);
        setProfileForm({ name: fresh.name, email: fresh.email });
        // Keep the cached user in sync without discarding any extra fields.
        const cached = JSON.parse(sessionStorage.getItem("user") || "{}");
        sessionStorage.setItem("user", JSON.stringify({ ...cached, ...res.data }));
      } catch (err) {
        if (!active) return;
        setProfileError(err.userMessage || t("settings.profile.loadError"));
        // Fall back to the session copy so the page is still usable.
        setProfileForm({ name: user.name, email: user.email });
      } finally {
        if (active) setProfileLoading(false);
      }
    }

    loadProfile();
    return () => {
      active = false;
    };
  }, []);

  // Persist notifications automatically and reflect a short confirmation.
  useEffect(() => {
    try {
      localStorage.setItem(NOTIFICATION_PREFS_KEY, JSON.stringify(notificationPrefs));
    } catch {
      /* ignore storage failures */
    }
  }, [notificationPrefs]);

  const roleLabel = useMemo(() => {
    const key =
      user.role === "admin"
        ? "sidebar.administrator"
        : user.role === "support"
          ? "sidebar.supportAgent"
          : "sidebar.employee";
    return t(key);
  }, [user.role, t]);

  async function handleProfileSave(event) {
    event.preventDefault();
    setProfileError("");
    setProfileSuccess("");

    if (!profileForm.name.trim()) {
      setProfileError(t("validation.required"));
      return;
    }

    setSavingProfile(true);
    try {
      const res = await api.patch("/auth/me", {
        name: profileForm.name.trim(),
        email: profileForm.email.trim(),
      });
      const updated = normalizeStoredUser(res.data);
      setUser(updated);
      setProfileForm({ name: updated.name, email: updated.email });
      const cached = JSON.parse(sessionStorage.getItem("user") || "{}");
      sessionStorage.setItem("user", JSON.stringify({ ...cached, ...res.data }));
      setProfileSuccess(t("settings.profile.saved"));
    } catch (err) {
      setProfileError(err.userMessage || t("settings.profile.saveFailed"));
    } finally {
      setSavingProfile(false);
    }
  }

  function toggleNotification(key) {
    setNotificationPrefs((prev) => ({ ...prev, [key]: !prev[key] }));
    setNotificationSaved(true);
    window.setTimeout(() => setNotificationSaved(false), 2500);
  }

  function handleThemeChange(value) {
    setPreference(value);
    setThemeSaved(true);
    window.setTimeout(() => setThemeSaved(false), 2500);
  }

  async function handlePasswordChange(e) {
    e.preventDefault();
    setPasswordError("");
    setPasswordSuccess("");

    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setPasswordError(t("settings.security.passwordsDoNotMatch"));
      return;
    }

    if (passwordForm.newPassword.length < 8) {
      setPasswordError(t("settings.security.passwordTooShort"));
      return;
    }

    setPasswordLoading(true);
    try {
      await api.post("/auth/change-password", {
        current_password: passwordForm.currentPassword,
        new_password: passwordForm.newPassword,
      });
      setPasswordSuccess(t("settings.security.passwordChanged"));
      setPasswordForm({ currentPassword: "", newPassword: "", confirmPassword: "" });
      setShowChangePassword(false);
    } catch (err) {
      setPasswordError(err.userMessage || t("settings.security.passwordChangeFailed"));
    } finally {
      setPasswordLoading(false);
    }
  }

  function handlePasswordInput(field, value) {
    setPasswordForm((prev) => ({ ...prev, [field]: value }));
    if (passwordError) setPasswordError("");
    if (passwordSuccess) setPasswordSuccess("");
  }

  return (
    <div className="settings-page">
      <div className="settings-header">
        <button className="back-button" onClick={() => navigate("/dashboard")}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div>
          <span className="page-eyebrow">{t("settings.workspaceSettings")}</span>
          <h1>{t("settings.title")}</h1>
          <p>{t("settings.subtitle")}</p>
        </div>
      </div>

      <div className="settings-grid">
        {/* ── Appearance ─────────────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <Palette size={20} />
            </div>
            <div>
              <h2>{t("settings.appearance.title")}</h2>
              <p>{t("settings.appearance.description")}</p>
            </div>
          </div>

          <div className="settings-list">
            <div className="theme-options" role="radiogroup" aria-label={t("settings.appearance.themeLabel")}>
              {THEME_OPTIONS.map((option) => {
                const Icon = option.icon;
                const active = preference === option.value;
                return (
                  <button
                    key={option.value}
                    type="button"
                    role="radio"
                    aria-checked={active}
                    className={`theme-card ${active ? "active" : ""}`}
                    onClick={() => handleThemeChange(option.value)}
                  >
                    <span className="theme-card-icon">
                      <Icon size={18} />
                    </span>
                    <span className="theme-card-copy">
                      <strong>{t(option.titleKey)}</strong>
                      <span>{t(option.descKey)}</span>
                    </span>
                    {active && <span className="theme-badge">{t("settings.appearance.active")}</span>}
                  </button>
                );
              })}
            </div>
            {themeSaved && (
              <div className="settings-inline-success">
                <CheckCircle2 size={14} /> {t("settings.appearance.themeSaved")}
              </div>
            )}
          </div>
        </section>

        {/* ── Language ───────────────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <Globe size={20} />
            </div>
            <div>
              <h2>{t("settings.language.title")}</h2>
              <p>{t("settings.language.description")}</p>
            </div>
          </div>
          <div className="settings-list">
            <LanguageSelector variant="settings" />
          </div>
        </section>

        {/* ── Account / Profile ──────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <User size={20} />
            </div>
            <div>
              <h2>{t("settings.profile.title")}</h2>
              <p>{t("settings.profile.description")}</p>
            </div>
          </div>

          {profileError && (
            <div className="settings-inline-error">
              <AlertCircle size={14} /> {profileError}
            </div>
          )}
          {profileSuccess && (
            <div className="settings-inline-success">
              <CheckCircle2 size={14} /> {profileSuccess}
            </div>
          )}

          <div className="profile-card">
            <div className="profile-avatar">
              {(user.name || user.email || "U").charAt(0).toUpperCase()}
            </div>
            <div className="profile-info">
              <h3>{user.name || "—"}</h3>
              <p>{user.email || "—"}</p>
              <span className="role-badge">{roleLabel}</span>
            </div>
          </div>

          {profileLoading ? (
            <div className="settings-loading">
              <Loader2 className="spin" size={18} /> {t("common.loading")}
            </div>
          ) : (
            <form className="profile-fields" onSubmit={handleProfileSave}>
              <div className="field">
                <label htmlFor="profile-name">{t("settings.profile.fullName")}</label>
                <input
                  id="profile-name"
                  type="text"
                  value={profileForm.name}
                  onChange={(e) => setProfileForm((prev) => ({ ...prev, name: e.target.value }))}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="profile-email">{t("settings.profile.email")}</label>
                <input
                  id="profile-email"
                  type="email"
                  value={profileForm.email}
                  onChange={(e) => setProfileForm((prev) => ({ ...prev, email: e.target.value }))}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="profile-role">{t("settings.profile.role")}</label>
                <input id="profile-role" type="text" value={roleLabel} disabled />
              </div>
              <div className="profile-actions">
                <button type="submit" className="primary-btn" disabled={savingProfile}>
                  {savingProfile ? (
                    <>
                      <Loader2 className="spin" size={14} /> {t("settings.profile.saving")}
                    </>
                  ) : (
                    t("settings.profile.save")
                  )}
                </button>
              </div>
            </form>
          )}
        </section>

        {/* ── Notifications ──────────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <Bell size={20} />
            </div>
            <div>
              <h2>{t("settings.notifications.title")}</h2>
              <p>{t("settings.notifications.description")}</p>
            </div>
          </div>
          <div className="settings-list">
            {[
              { key: "emailNotifications", titleKey: "emailNotifications", descKey: "emailDescription" },
              { key: "inAppNotifications", titleKey: "inAppNotifications", descKey: "inAppDescription" },
              { key: "assignmentAlerts", titleKey: "assignmentAlerts", descKey: "assignmentDescription" },
              { key: "statusChanges", titleKey: "statusChanges", descKey: "statusDescription" },
            ].map((item) => (
              <label className="toggle-item" key={item.key}>
                <div>
                  <strong>{t(`settings.notifications.${item.titleKey}`)}</strong>
                  <span>{t(`settings.notifications.${item.descKey}`)}</span>
                </div>
                <input
                  type="checkbox"
                  checked={Boolean(notificationPrefs[item.key])}
                  onChange={() => toggleNotification(item.key)}
                />
                <span className="toggle-slider" />
              </label>
            ))}
          </div>
          {notificationSaved && (
            <div className="settings-inline-success">
              <CheckCircle2 size={14} /> {t("settings.notifications.preferencesSaved")}
            </div>
          )}
          <p className="settings-note">{t("settings.notifications.browserNote")}</p>
        </section>

        {/* ── Security ───────────────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <Shield size={20} />
            </div>
            <div>
              <h2>{t("settings.security.title")}</h2>
              <p>{t("settings.security.description")}</p>
            </div>
          </div>
          <div className="settings-list">
            <div className="security-item">
              <div>
                <strong>{t("settings.security.changePassword")}</strong>
                <span>{t("settings.security.changePasswordDesc")}</span>
              </div>
              <button
                className="secondary-btn"
                onClick={() => {
                  setShowChangePassword(true);
                  setPasswordForm({ currentPassword: "", newPassword: "", confirmPassword: "" });
                  setPasswordError("");
                  setPasswordSuccess("");
                }}
              >
                {t("settings.security.changePassword")}
              </button>
            </div>
            {passwordSuccess && (
              <div className="settings-inline-success">
                <CheckCircle2 size={14} /> {passwordSuccess}
              </div>
            )}
          </div>

          {showChangePassword && (
            <div className="modal-overlay" onClick={() => setShowChangePassword(false)}>
              <div className="modal" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3>{t("settings.security.changePassword")}</h3>
                  <button className="modal-close" onClick={() => setShowChangePassword(false)}>
                    <span>&times;</span>
                  </button>
                </div>
                <form onSubmit={handlePasswordChange}>
                  {passwordError && <div className="modal-error"><AlertCircle size={14} /> {passwordError}</div>}
                  {passwordSuccess && <div className="modal-success"><CheckCircle2 size={14} /> {passwordSuccess}</div>}

                  <div className="form-group">
                    <label>{t("settings.security.currentPassword")}</label>
                    <div className="password-input-wrapper">
                      <Lock size={18} />
                      <input
                        type={showCurrentPassword ? "text" : "password"}
                        placeholder={t("settings.security.currentPasswordPlaceholder")}
                        value={passwordForm.currentPassword}
                        onChange={(e) => handlePasswordInput("currentPassword", e.target.value)}
                        required
                      />
                      <button
                        type="button"
                        className="password-toggle"
                        onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                        aria-label={showCurrentPassword ? t("auth.hidePassword") : t("auth.showPassword")}
                      >
                        {showCurrentPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                      </button>
                    </div>
                  </div>

                  <div className="form-group">
                    <label>{t("settings.security.newPassword")}</label>
                    <div className="password-input-wrapper">
                      <Lock size={18} />
                      <input
                        type={showNewPassword ? "text" : "password"}
                        placeholder={t("settings.security.newPasswordPlaceholder")}
                        value={passwordForm.newPassword}
                        onChange={(e) => handlePasswordInput("newPassword", e.target.value)}
                        required
                        minLength={8}
                      />
                      <button
                        type="button"
                        className="password-toggle"
                        onClick={() => setShowNewPassword(!showNewPassword)}
                        aria-label={showNewPassword ? t("auth.hidePassword") : t("auth.showPassword")}
                      >
                        {showNewPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                      </button>
                    </div>
                  </div>

                  <div className="form-group">
                    <label>{t("settings.security.confirmPassword")}</label>
                    <div className="password-input-wrapper">
                      <Lock size={18} />
                      <input
                        type={showConfirmPassword ? "text" : "password"}
                        placeholder={t("settings.security.confirmPasswordPlaceholder")}
                        value={passwordForm.confirmPassword}
                        onChange={(e) => handlePasswordInput("confirmPassword", e.target.value)}
                        required
                      />
                      <button
                        type="button"
                        className="password-toggle"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        aria-label={showConfirmPassword ? t("auth.hidePassword") : t("auth.showPassword")}
                      >
                        {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                      </button>
                    </div>
                  </div>

                  <div className="modal-actions">
                    <button type="button" className="secondary-btn" onClick={() => setShowChangePassword(false)}>
                      {t("common.cancel")}
                    </button>
                    <button type="submit" className="primary-btn" disabled={passwordLoading}>
                      {passwordLoading ? (
                        <> <Loader2 className="spin" size={16} /> {t("common.save")} </>
                      ) : (
                        t("common.save")
                      )}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}
        </section>

        {/* ── About ──────────────────────────────────────────────── */}
        <section className="settings-panel">
          <div className="panel-header">
            <div className="panel-icon">
              <CheckCircle2 size={20} />
            </div>
            <div>
              <h2>{t("settings.about.title")}</h2>
              <p>{t("settings.about.description")}</p>
            </div>
          </div>
          <div className="about-card">
            <div className="about-info">
              <h3>{t("settings.about.appName")}</h3>
              <p>{t("settings.about.version")}</p>
              <p>{t("settings.about.description")}</p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
