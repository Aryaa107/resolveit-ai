import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  BarChart2,
  PieChart,
  TrendingUp,
  ArrowLeft,
  RefreshCw,
  Loader2,
  AlertCircle,
  Users,
  Ticket,
  Clock,
  Target,
} from "lucide-react";
import api from "../services/api";
import { LineChart, DonutChart } from "../components/Charts";
import "./Analytics.css";

export default function Analytics() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [summaryRes, ticketsRes] = await Promise.all([
        api.get("/analytics/summary"),
        api.get("/tickets"),
      ]);
      setSummary(summaryRes.data);
      setTickets(ticketsRes.data);
    } catch (err) {
      setError(err.userMessage || t("analytics.loadError"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const trendData = tickets.length > 0 ? tickets.reduce((acc, t) => {
    const date = new Date(t.created_at);
    date.setHours(0, 0, 0, 0);
    const key = date.toISOString().split("T")[0];
    acc[key] = (acc[key] || 0) + 1;
    return acc;
  }, {}) : {};

  const last7Days = Array.from({ length: 7 }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - (6 - i));
    d.setHours(0, 0, 0, 0);
    return d.toISOString().split("T")[0];
  });

  const trendLabels = last7Days.map(d => new Date(d).toLocaleDateString(undefined, { weekday: 'short' }));
  const trendCreated = last7Days.map(d => trendData[d] || 0);
  const trendResolved = last7Days.map(d => {
    const resolved = tickets.filter(t => {
      const updated = new Date(t.updated_at || t.created_at);
      updated.setHours(0, 0, 0, 0);
      return updated.toISOString().split("T")[0] === d && ["Resolved", "Closed"].includes(t.status);
    }).length;
    return resolved;
  });

  const statusData = summary?.tickets_by_status ? Object.entries(summary.tickets_by_status).map(([label, value], i) => ({
    label,
    value,
    color: ["#A65D80", "#C99B6E", "#DDA9BE", "#5F8A6E", "#B7A4AD"][i % 5],
  })) : [];

  const priorityData = summary?.tickets_by_priority ? Object.entries(summary.tickets_by_priority).map(([label, value], i) => ({
    label,
    value,
    color: ["#A8B9A1", "#D9B25F", "#D98657", "#C05A6E"][i % 4],
  })) : [];

  const categoryData = summary?.tickets_by_category ? Object.entries(summary.tickets_by_category).map(([label, value], i) => ({
    label,
    value,
    color: ["#A65D80", "#DDA9BE", "#A8B9A1", "#C99B6E", "#8C7BA6", "#E3C0CE", "#7E9BA6"][i % 7],
  })) : [];

  const totalTickets = summary?.total_tickets ?? tickets.length;
  const resolvedTickets = summary?.resolved_tickets ?? tickets.filter(t => ["Resolved", "Closed"].includes(t.status)).length;
  const resolutionRate = totalTickets > 0 ? Math.round((resolvedTickets / totalTickets) * 1000) / 10 : 0;
  const openTickets = tickets.filter(t => t.status === "Open").length;
  const highPriorityTickets = tickets.filter(t => ["High", "Critical"].includes(t.priority)).length;
  const avgResolutionDays = tickets.length > 0 ? (tickets
    .filter(t => ["Resolved", "Closed"].includes(t.status))
    .reduce((sum, t) => sum + (new Date(t.updated_at) - new Date(t.created_at)) / (1000 * 60 * 60 * 24), 0) / 
    tickets.filter(t => ["Resolved", "Closed"].includes(t.status)).length).toFixed(1) : 0;

  const statCards = [
    {
      label: t("analytics.keyMetrics.totalTickets"),
      value: totalTickets,
      icon: Ticket,
      tone: "mauve",
      trend: `${trendCreated.reduce((a, b) => a + b, 0)} ${t("analytics.keyMetrics.thisWeek")}`,
      color: "#A65D80",
    },
    {
      label: t("analytics.keyMetrics.resolved"),
      value: resolvedTickets,
      icon: Target,
      tone: "sage",
      trend: `${resolutionRate}% ${t("analytics.keyMetrics.resolutionRate")}`,
      color: "#5F8A6E",
    },
    {
      label: t("analytics.keyMetrics.openTickets"),
      value: openTickets,
      icon: Clock,
      tone: "lavender",
      trend: `${highPriorityTickets} ${t("analytics.keyMetrics.highPriority")}`,
      color: "#8C7BA6",
    },
    {
      label: t("analytics.keyMetrics.avgResolution"),
      value: `${avgResolutionDays}d`,
      icon: TrendingUp,
      tone: "rose",
      trend: t("analytics.keyMetrics.avgDaysToResolve"),
      color: "#D98CA6",
    },
  ];

  return (
    <div className="analytics-page">
      <div className="analytics-header">
        <button className="back-button" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div>
          <span className="page-eyebrow">{t("analytics.analyticsReporting")}</span>
          <h1>{t("analytics.title")}</h1>
          <p>{t("analytics.subtitle")}</p>
        </div>
        <button className="refresh-btn" onClick={load} disabled={loading}>
          {loading ? <Loader2 className="spin" size={16} /> : <RefreshCw size={16} />} {t("common.refresh")}
        </button>
      </div>

      {error && <div className="analytics-error"><AlertCircle size={16} /> {error}</div>}

      <section className="analytics-stats">
        {statCards.map((card) => (
          <div key={card.label} className={`stat-card tone-${card.tone}`}>
            <div className="stat-icon" style={{ background: `${card.color}15`, color: card.color }}>
              <card.icon size={20} />
            </div>
            <div className="stat-content">
              <div className="stat-main">
                <span className="stat-label">{card.label}</span>
                <strong className="stat-value">{card.value}</strong>
              </div>
              <span className="stat-trend">{card.trend}</span>
            </div>
          </div>
        ))}
      </section>

      <div className="analytics-grid">
        <div className="analytics-panel">
          <div className="panel-header">
            <h2>{t("analytics.charts.ticketTrends")}</h2>
            <p>{t("analytics.charts.trendsDescription")}</p>
          </div>
          <div className="chart-container">
            {(trendCreated.some(v => v > 0) || trendResolved.some(v => v > 0)) ? (
              <LineChart
                labels={trendLabels}
                series={[
                  { name: t("analytics.charts.created"), color: "#A65D80", values: trendCreated },
                  { name: t("analytics.charts.resolved"), color: "#5F8A6E", values: trendResolved },
                ]}
                height={280}
              />
            ) : (
              <div className="chart-empty">
                <BarChart2 size={32} />
                <strong>{t("analytics.charts.noTrendData")}</strong>
                <span>{t("analytics.charts.noTrendHint")}</span>
              </div>
            )}
          </div>
          <div className="chart-legend">
            <span><i className="dot" style={{ background: "#A65D80" }} /> {t("analytics.charts.created")}</span>
            <span><i className="dot" style={{ background: "#5F8A6E" }} /> {t("analytics.charts.resolved")}</span>
          </div>
        </div>

        <div className="analytics-panel">
          <div className="panel-header">
            <h2>{t("analytics.charts.byStatus")}</h2>
            <p>{t("analytics.charts.statusDescription")}</p>
          </div>
          <div className="chart-container">
            {statusData.length ? (
              <div className="donut-with-legend">
                <DonutChart data={statusData} size={200} />
                <ul className="donut-legend">
                  {statusData.map((slice) => (
                    <li key={slice.label}>
                      <span className="legend-swatch" style={{ background: slice.color }} />
                      <span className="legend-label">{slice.label}</span>
                      <strong>{slice.value}</strong>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="chart-empty">
                <PieChart size={32} />
                <strong>{t("analytics.charts.noStatusData")}</strong>
                <span>{t("analytics.charts.noStatusHint")}</span>
              </div>
            )}
          </div>
        </div>

        <div className="analytics-panel">
          <div className="panel-header">
            <h2>{t("analytics.charts.byPriority")}</h2>
            <p>{t("analytics.charts.priorityDescription")}</p>
          </div>
          <div className="chart-container">
            {priorityData.length ? (
              <div className="donut-with-legend">
                <DonutChart data={priorityData} size={200} />
                <ul className="donut-legend">
                  {priorityData.map((slice) => (
                    <li key={slice.label}>
                      <span className="legend-swatch" style={{ background: slice.color }} />
                      <span className="legend-label">{slice.label}</span>
                      <strong>{slice.value}</strong>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="chart-empty">
                <Target size={32} />
                <strong>{t("analytics.charts.noPriorityData")}</strong>
                <span>{t("analytics.charts.noPriorityHint")}</span>
              </div>
            )}
          </div>
        </div>

        <div className="analytics-panel">
          <div className="panel-header">
            <h2>{t("analytics.charts.byCategory")}</h2>
            <p>{t("analytics.charts.categoryDescription")}</p>
          </div>
          <div className="chart-container">
            {categoryData.length ? (
              <div className="donut-with-legend">
                <DonutChart data={categoryData} size={200} />
                <ul className="donut-legend">
                  {categoryData.map((slice) => (
                    <li key={slice.label}>
                      <span className="legend-swatch" style={{ background: slice.color }} />
                      <span className="legend-label">{slice.label}</span>
                      <strong>{slice.value}</strong>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="chart-empty">
                <Users size={32} />
                <strong>{t("analytics.charts.noCategoryData")}</strong>
                <span>{t("analytics.charts.noCategoryHint")}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      <section className="analytics-detail">
        <div className="analytics-panel">
          <div className="panel-header">
            <h2>{t("analytics.detailedBreakdown")}</h2>
            <p>{t("analytics.detailDescription")}</p>
          </div>
          <div className="detail-grid">
            <div className="detail-section">
              <h3>{t("analytics.byStatus")}</h3>
              <ul className="detail-list">
                {statusData.length ? statusData.map(s => (
                  <li key={s.label}><span>{s.label}</span><strong>{s.value}</strong></li>
                )) : <li className="detail-empty">{t("analytics.noData")}</li>}
              </ul>
            </div>
            <div className="detail-section">
              <h3>{t("analytics.byPriority")}</h3>
              <ul className="detail-list">
                {priorityData.length ? priorityData.map(s => (
                  <li key={s.label}><span>{s.label}</span><strong>{s.value}</strong></li>
                )) : <li className="detail-empty">{t("analytics.noData")}</li>}
              </ul>
            </div>
            <div className="detail-section">
              <h3>{t("analytics.byCategory")}</h3>
              <ul className="detail-list">
                {categoryData.length ? categoryData.map(s => (
                  <li key={s.label}><span>{s.label}</span><strong>{s.value}</strong></li>
                )) : <li className="detail-empty">{t("analytics.noData")}</li>}
              </ul>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}