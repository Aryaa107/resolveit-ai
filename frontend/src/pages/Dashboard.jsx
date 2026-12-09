import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  Ticket as TicketIcon,
  Inbox,
  Percent,
  Loader,
  AlertCircle,
  RefreshCw,
  ArrowRight,
  Sparkles,
  ArrowUpRight,
  CheckCircle2,
  Flag,
  ClipboardList,
  Timer,
  Activity,
  CircleDot,
  PlusCircle,
} from "lucide-react";

import api from "../services/api";
import AiOrb from "../components/AiOrb";
import { LineChart, DonutChart, Sparkline } from "../components/Charts";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import { useFormat, CATEGORY_COLORS, buildWeeklyTrend } from "../services/format";
import "./Dashboard.css";

// Role identifier → dashboard title / description keys.
// Role names (admin / support / employee) are never shown as dashboard titles.
const ROLE_TITLE = {
  admin: "dashboard.roles.admin",
  support: "dashboard.roles.support",
  employee: "dashboard.roles.employee",
};

const ROLE_DESC = {
  admin: "dashboard.adminDashboardDesc",
  support: "dashboard.supportDashboardDesc",
  employee: "dashboard.employeeDashboardDesc",
};

// Always render a current status string, even if a value doesn't match.
function normaliseStatus(value) {
  return String(value || "").replace(/^TicketStatus\./, "").trim();
}

function EmptyState({ icon: Icon = Inbox, title, hint }) {
  return (
    <div className="dash-empty">
      <Icon size={22} />
      <strong>{title}</strong>
      {hint && <span>{hint}</span>}
    </div>
  );
}

export default function Dashboard() {
  const { t } = useTranslation();
  const { formatDate } = useFormat();
  const navigate = useNavigate();
  const user = JSON.parse(sessionStorage.getItem("user") || "{}");

  // Role name (never a raw identifier) plus a role-specific description.
  const roleTitleKey = ROLE_TITLE[user.role] || ROLE_TITLE.employee;
  const roleDescKey = ROLE_DESC[user.role] || ROLE_DESC.employee;
  const greetingName = user.name || user.email || "";

  const [tickets, setTickets] = useState([]);
  const [summary, setSummary] = useState(null);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ticketsRes, activityRes] = await Promise.all([
        api.get("/tickets"),
        api.get("/tickets/activity").catch(() => ({ data: [] })),
      ]);

      setTickets(ticketsRes.data);
      setActivity(activityRes.data);

      if (user.role === "admin") {
        try {
          const summaryRes = await api.get("/analytics/summary");
          setSummary(summaryRes.data);
        } catch {
          setSummary(null);
        }
      } else {
        setSummary(null);
      }
    } catch (err) {
      setError(err.userMessage || t("dashboard.errorLoading"));
    } finally {
      setLoading(false);
    }
  }, [user.role, t]);

  useEffect(() => {
    load();
  }, [load]);

  const metrics = useMemo(() => {
    const total = summary?.total_tickets ?? tickets.length;
    const statusMap = summary?.tickets_by_status ?? tickets.reduce((acc, t) => {
      const key = normaliseStatus(t.status);
      acc[key] = (acc[key] || 0) + 1;
      return acc;
    }, {});

    const open = statusMap.Open || 0;
    const assigned = statusMap.Assigned || 0;
    const inProgress = statusMap["In Progress"] || 0;
    const resolved =
      summary?.resolved_tickets ??
      (statusMap.Resolved || 0) + (statusMap.Closed || 0);
    const rate =
      summary?.resolution_rate_percentage ??
      (total ? Math.round((resolved / total) * 1000) / 10 : 0);

    return { total, open, assigned, inProgress, resolved, rate };
  }, [summary, tickets]);

  const trend = useMemo(() => buildWeeklyTrend(tickets), [tickets]);

  const categoryData = useMemo(() => {
    const source = summary?.tickets_by_category ?? tickets.reduce((acc, t) => {
      acc[t.category] = (acc[t.category] || 0) + 1;
      return acc;
    }, {});

    return Object.entries(source)
      .map(([label, value], i) => ({
        label,
        value,
        color: CATEGORY_COLORS[i % CATEGORY_COLORS.length],
      }))
      .sort((a, b) => b.value - a.value);
  }, [summary, tickets]);

  const recentTickets = useMemo(
    () =>
      [...tickets]
        .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
        .slice(0, 5),
    [tickets]
  );

  const pendingTickets = useMemo(
    () =>
      tickets
        .filter((t) => ["Assigned", "In Progress", "Open"].includes(normaliseStatus(t.status)))
        .slice(0, 5),
    [tickets]
  );

  const highPriority = useMemo(
    () => tickets.filter((t) => ["High", "Critical"].includes(t.priority)).length,
    [tickets]
  );

  const pendingAssignments = useMemo(
    () => tickets.filter((t) => !t.assigned_to_name && normaliseStatus(t.status) !== "Closed").length,
    [tickets]
  );

  const resolutionRateSeries = useMemo(() => {
    const total = metrics.total || 1;
    return trend.resolved.map((v, i) =>
      Math.round(((v + (metrics.resolved ? 1 : 0)) / total) * 100 + i * 0.4)
    );
  }, [trend, metrics]);

  const statCards = [
    {
      key: "total",
      label: t("dashboard.statistics.totalTickets"),
      value: metrics.total,
      icon: TicketIcon,
      tone: "mauve",
      series: trend.created,
      foot: `${trend.created.reduce((a, b) => a + b, 0)} ${t("dashboard.statistics.createdThisWeek")}`,
    },
    {
      key: "open",
      label: t("dashboard.statistics.openTickets"),
      value: metrics.open,
      icon: Inbox,
      tone: "lavender",
      series: trend.created,
      foot: `${metrics.assigned} ${t("dashboard.statistics.assignedInProgress")}`,
    },
    {
      key: "rate",
      label: t("dashboard.statistics.resolutionRate"),
      value: `${metrics.rate}%`,
      icon: Percent,
      tone: "sage",
      series: resolutionRateSeries,
      foot: `${metrics.resolved} ${t("dashboard.statistics.resolvedOverall")}`,
    },
    {
      key: "progress",
      label: t("dashboard.statistics.inProgress"),
      value: metrics.inProgress,
      icon: Loader,
      tone: "rose",
      series: trend.resolved,
      foot: `${metrics.assigned} ${t("dashboard.statistics.awaitingStart")}`,
    },
  ];

  return (
    <div className="dash fade-rise">
      <header className="dash-heading">
        <div>
          <span className="page-eyebrow">{t("dashboard.workspace")}</span>
          <h1>{t(roleTitleKey)}</h1>
          <p className="dash-heading-sub">
            {t("dashboard.greeting", { name: greetingName })} · {t(roleDescKey)}
          </p>
        </div>
      </header>

      {error && (
        <div className="dash-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={load}>
            <RefreshCw size={14} /> {t("common.retry")}
          </button>
        </div>
      )}

      <section className="dash-hero-row">
        <div className="dash-hero">
          <div className="hero-glow hero-glow-a" />
          <div className="hero-glow hero-glow-b" />
          <div className="hero-copy">
            <span className="hero-tag">
              <Sparkles size={13} /> {t("dashboard.aiPoweredServiceDesk")}
            </span>
            <h1>
              {t("dashboard.heroTitle")}<br />
              <em>{t("dashboard.heroSubtitle")}</em>
            </h1>
            <p>{t("dashboard.heroDescription")}</p>
            <div className="hero-actions">
              <button
                className="hero-primary"
                onClick={() => navigate("/dashboard/create-ticket")}
              >
                <PlusCircle size={16} /> {t("dashboard.createTicket")}
              </button>
              <button
                className="hero-secondary"
                onClick={() => navigate(user.role === "employee" ? "/dashboard/my-tickets" : "/dashboard/tickets")}
              >
                {t("dashboard.viewAllTickets")} <ArrowRight size={15} />
              </button>
            </div>
          </div>
          <div className="hero-art">
            <AiOrb />
          </div>
        </div>

        <div className="dash-stat-stack">
          {loading && !tickets.length
            ? Array.from({ length: 4 }).map((_, i) => (
                <div className="stat-mini skeleton" key={i} />
              ))
            : statCards.map((card) => {
                const Icon = card.icon;
                return (
                  <div className={`stat-mini tone-${card.tone}`} key={card.key}>
                    <div className="stat-mini-head">
                      <span className="stat-mini-icon">
                        <Icon size={16} />
                      </span>
                      <span className="stat-mini-label">{card.label}</span>
                    </div>
                    <div className="stat-mini-body">
                      <strong>{card.value}</strong>
                      <Sparkline points={card.series} />
                    </div>
                    <span className="stat-mini-foot">{card.foot}</span>
                  </div>
                );
              })}
        </div>
      </section>

      <section className="dash-grid-two">
        <div className="dash-panel">
          <div className="panel-head">
            <div>
              <h2>{t("dashboard.charts.ticketTrends")}</h2>
              <p>{t("dashboard.charts.trendsDescription")}</p>
            </div>
            <div className="chart-legend">
              <span><i className="dot mauve" /> {t("dashboard.charts.created")}</span>
              <span><i className="dot sage" /> {t("dashboard.charts.resolved")}</span>
            </div>
          </div>

          {trend.created.some((v) => v > 0) || trend.resolved.some((v) => v > 0) ? (
            <LineChart
              labels={trend.labels}
              series={[
                { name: t("dashboard.charts.created"), color: "var(--chart-created)", values: trend.created },
                { name: t("dashboard.charts.resolved"), color: "var(--chart-resolved)", values: trend.resolved },
              ]}
            />
          ) : (
            <EmptyState
              icon={Activity}
              title={t("dashboard.charts.noActivity")}
              hint={t("dashboard.charts.noActivityHint")}
            />
          )}
        </div>

        <div className="dash-panel">
          <div className="panel-head">
            <div>
              <h2>{t("dashboard.charts.ticketsByCategory")}</h2>
              <p>{t("dashboard.charts.categoryDescription")}</p>
            </div>
          </div>

          {categoryData.length ? (
            <div className="donut-wrap">
              <DonutChart data={categoryData} />
              <ul className="donut-legend">
                {categoryData.map((slice) => (
                  <li key={slice.label}>
                    <span className="legend-swatch" style={{ background: slice.color }} />
                    <span className="legend-name">{slice.label}</span>
                    <strong>{slice.value}</strong>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <EmptyState icon={Inbox} title={t("dashboard.charts.noCategories")} hint={t("dashboard.charts.noCategoriesHint")} />
          )}
        </div>
      </section>

      <section className="dash-grid-three">
        <div className="dash-panel span-two">
          <div className="panel-head">
            <div>
              <h2>{t("dashboard.recentTickets")}</h2>
              <p>{t("dashboard.recentDescription")}</p>
            </div>
            <button className="link-btn" onClick={() => navigate("/dashboard/tickets")}>
              {t("dashboard.viewAll")} <ArrowUpRight size={14} />
            </button>
          </div>

          {recentTickets.length ? (
            <div className="recent-list">
              <div className="recent-row recent-head">
                <span>{t("dashboard.ticket")}</span>
                <span>{t("dashboard.priority")}</span>
                <span>{t("dashboard.status")}</span>
                <span>{t("dashboard.date")}</span>
              </div>
              {recentTickets.map((ticket) => (
                <button
                  key={ticket.id}
                  className="recent-row recent-item"
                  onClick={() => navigate(`/dashboard/tickets/${ticket.id}`)}
                >
                  <span className="recent-title-cell">
                    <strong>#{ticket.id}</strong>
                    <span className="recent-title">{ticket.title}</span>
                    <span className="recent-cat">{ticket.category}</span>
                  </span>
                  <span><PriorityBadge priority={ticket.priority} /></span>
                  <span><StatusBadge status={ticket.status} /></span>
                  <span className="recent-date">{formatDate(ticket.created_at)}</span>
                </button>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={TicketIcon}
              title={t("dashboard.noTickets")}
              hint={t("dashboard.noTicketsHint")}
            />
          )}
        </div>

        <div className="dash-panel">
          <div className="panel-head">
            <div>
              <h2>{t("dashboard.pendingAssignments")}</h2>
              <p>{t("dashboard.pendingDescription")}</p>
            </div>
          </div>

          {pendingTickets.length ? (
            <ul className="pending-list">
              {pendingTickets.map((ticket) => (
                <li key={ticket.id} className="pending-item">
                  <span className={`pending-status ${normaliseStatus(ticket.status).toLowerCase().replace(/\s+/g, "-")}`}>
                    <CircleDot size={13} />
                  </span>
                  <div className="pending-copy">
                    <strong>#{ticket.id} · {ticket.title}</strong>
                    <span>
                      {ticket.assigned_to_name
                        ? `${t("dashboard.assignedTo")} ${ticket.assigned_to_name}`
                        : t("dashboard.unassigned")}
                    </span>
                  </div>
                  <StatusBadge status={ticket.status} />
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon={CheckCircle2} title={t("dashboard.allCaughtUp")} hint={t("dashboard.noPendingHint")} />
          )}
        </div>

        <div className="dash-panel">
          <div className="panel-head">
            <div>
              <h2>{t("dashboard.ticketActivity")}</h2>
              <p>{t("dashboard.activityDescription")}</p>
            </div>
          </div>

          {activity.length ? (
            <ul className="activity-list">
              {activity.slice(0, 5).map((event) => (
                <li key={event.id} className="activity-item">
                  <span className={`activity-dot ${String(event.event_type || "").toLowerCase().replace(/\s+/g, "-")}`} />
                  <div className="activity-copy">
                    <strong>
                      {t(`notifications.types.${String(event.event_type || "").toLowerCase().replace(/\s+/g, "")}`, {
                        defaultValue: event.event_type,
                      })}
                      {" · "}#{event.ticket_id}
                    </strong>
                    <span>
                      {event.user_name ? `${event.user_name} · ` : ""}
                      {event.note && <em>{event.note}</em>}
                    </span>
                    <span>{t("dashboard.by")} {event.user_name || "—"} · {event.created_at ? new Date(event.created_at).toLocaleString() : ""}</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon={Activity} title={t("dashboard.noActivityYet")} hint={t("dashboard.noActivityHint")} />
          )}
        </div>
      </section>

      <section className="dash-strip">
        <div className="strip-item">
          <span className="strip-icon sage"><CheckCircle2 size={17} /></span>
          <div>
            <strong>{metrics.resolved}</strong>
            <span>{t("dashboard.summary.resolvedTickets")}</span>
          </div>
        </div>
        <div className="strip-item">
          <span className="strip-icon rose"><Flag size={17} /></span>
          <div>
            <strong>{highPriority}</strong>
            <span>{t("dashboard.summary.highPriorityTickets")}</span>
          </div>
        </div>
        <div className="strip-item">
          <span className="strip-icon lavender"><ClipboardList size={17} /></span>
          <div>
            <strong>{pendingAssignments}</strong>
            <span>{t("dashboard.summary.pendingAssignments")}</span>
          </div>
        </div>
        <div className="strip-item">
          <span className="strip-icon mauve"><Timer size={17} /></span>
          <div>
            <strong>{metrics.rate}%</strong>
            <span>{t("dashboard.summary.resolutionRate")}</span>
          </div>
        </div>
      </section>
    </div>
  );
}
