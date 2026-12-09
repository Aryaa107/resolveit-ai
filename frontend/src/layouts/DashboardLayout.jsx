import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  LayoutDashboard,
  Ticket,
  PlusCircle,
  ClipboardList,
  Sparkles,
  BarChart3,
  Bell,
  Settings,
  LogOut,
  Menu,
  X,
  ShieldCheck,
} from "lucide-react";

import api from "../services/api";
import LanguageSelector from "../components/LanguageSelector";
import ThemeToggle from "../components/ThemeToggle";
import "./DashboardLayout.css";


function DashboardLayout() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const user = JSON.parse(sessionStorage.getItem("user") || "{}");
  const role = user.role || "employee";




  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unread, setUnread] = useState(0);

  const navigation = [
    { label: "sidebar.dashboard", path: "/dashboard", icon: LayoutDashboard, roles: ["admin", "support", "employee"], end: true },
    { label: "sidebar.myTickets", path: "/dashboard/my-tickets", icon: Ticket, roles: ["employee"] },
    { label: "sidebar.allTickets", path: "/dashboard/tickets", icon: Ticket, roles: ["admin", "support"] },
    { label: "sidebar.createTicket", path: "/dashboard/create-ticket", icon: PlusCircle, roles: ["admin", "support", "employee"] },
    { label: "sidebar.assignments", path: "/dashboard/assignments", icon: ClipboardList, roles: ["admin", "support"] },
    { label: "sidebar.aiAssistant", path: "/dashboard/ai-assistant", icon: Sparkles, roles: ["admin", "support", "employee"] },
    { label: "sidebar.analytics", path: "/dashboard/analytics", icon: BarChart3, roles: ["admin"] },
    { label: "sidebar.settings", path: "/dashboard/settings", icon: Settings, roles: ["admin", "support", "employee"] },
  ];


  useEffect(() => {
    let active = true;
    async function loadActivityCount() {
      try {
        const res = await api.get("/tickets/activity");
        if (!active) return;
        const seen = Number(sessionStorage.getItem("seen_activity") || 0);
        setUnread(Math.max(res.data.length - seen, 0));
      } catch {
        if (active) setUnread(0);
      }
    }
    loadActivityCount();
    return () => {
      active = false;
    };
  }, [location.pathname]);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  function logout() {
    sessionStorage.clear();
    navigate("/", { replace: true });
  }

  const visibleNav = navigation.filter((item) => item.roles.includes(role));

  return (
    <div className={`dashboard-shell${sidebarOpen ? " sidebar-visible" : ""}`}>
      <div
        className="sidebar-scrim"
        onClick={() => setSidebarOpen(false)}
        aria-hidden="true"
      />

      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <ShieldCheck size={22} />
          </div>
          <div className="brand-text">
            <h2>
              ResolveIT <span>AI</span>
            </h2>
            <p>{t("sidebar.workspace")}</p>
          </div>
          <button
            className="sidebar-close"
            onClick={() => setSidebarOpen(false)}
            aria-label={t("common.close")}
          >
            <X size={18} />
          </button>
        </div>

        <div className="sidebar-section-label">{t("sidebar.workspace")}</div>

        <nav className="sidebar-nav">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end ?? item.path === "/dashboard"}
                className={({ isActive }) =>
                  isActive ? "nav-item active" : "nav-item"
                }
              >
                <Icon size={18} />
                <span>{t(item.label)}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="sidebar-upgrade">
          <div className="upgrade-icon">
            <Sparkles size={16} />
          </div>
          <strong>{t("sidebar.aiAssistReady")}</strong>
          <p>{t("sidebar.aiAssistDesc")}</p>
          <button onClick={() => navigate("/dashboard/ai-assistant")}>
            {t("sidebar.openAssistant")}
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="user-card">
            <div className="user-avatar">
              {(user.name || "U").charAt(0).toUpperCase()}
            </div>
            <div className="user-info">
              <strong>{user.name || user.email || "—"}</strong>
              <span>{t(`sidebar.${role === "admin" ? "administrator" : role === "support" ? "supportAgent" : "employee"}`)}</span>
            </div>
            <button
              className="icon-ghost"
              onClick={logout}
              title={t("sidebar.signOut")}
              aria-label={t("sidebar.signOut")}
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="menu-toggle"
              onClick={() => setSidebarOpen(true)}
              aria-label={t("common.open")}
            >
              <Menu size={20} />
            </button>
            <div>
              <span className="topbar-eyebrow">{t("topbar.serviceDesk")}</span>
              <h3>{t("dashboard.itServiceManagement")}</h3>
            </div>
          </div>

          <div className="topbar-right">
            <span className="system-online">
              <span className="status-dot" />
              {t("dashboard.systemOnline")}
            </span>
            <button
              className="topbar-icon"
              onClick={() => navigate("/dashboard/notifications")}
              aria-label={t("topbar.notifications")}
            >
              <Bell size={18} />
              {unread > 0 && <span className="topbar-dot" />}
            </button>
            <LanguageSelector variant="topbar" />
            <ThemeToggle />
            <button
              className="topbar-icon"
              onClick={() => navigate("/dashboard/settings")}
              aria-label={t("topbar.settings")}
            >
              <Settings size={18} />
            </button>
          </div>
        </header>

        <section className="dashboard-content">
          <Outlet />
        </section>
      </main>
    </div>
  );
}

export default DashboardLayout;
