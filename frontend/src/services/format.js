import { useTranslation } from "react-i18next";

const LOCALE_MAP = {
  en: "en-IN",
  hi: "hi-IN",
  mr: "mr-IN",
};

export function useFormat() {
  const { i18n } = useTranslation();
  const locale = LOCALE_MAP[i18n.language] || "en-IN";

  function formatDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleDateString(locale, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }

  function formatDateTime(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString(locale, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }

  function relativeTime(value) {
    if (!value) return "";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "";
    const diff = Date.now() - date.getTime();
    const mins = Math.round(diff / 60000);
    if (mins < 1) return "just now";
    if (mins < 60) return `${mins}m ago`;
    const hours = Math.round(mins / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.round(hours / 24);
    if (days < 30) return `${days}d ago`;
    return formatDate(value);
  }

  function formatNumber(value) {
    if (value === undefined || value === null) return "—";
    return new Intl.NumberFormat(locale).format(value);
  }

  return { formatDate, formatDateTime, relativeTime, formatNumber, locale };
}

export const CATEGORY_COLORS = [
  "#A65D80",
  "#DDA9BE",
  "#A8B9A1",
  "#C99B6E",
  "#8C7BA6",
  "#E3C0CE",
  "#7E9BA6",
];

export const STATUS_COLORS = {
  Open: "#8C7BA6",
  Assigned: "#C99B6E",
  "In Progress": "#A65D80",
  Resolved: "#5F8A6E",
  Closed: "#B7A4AD",
};

export const PRIORITY_COLORS = {
  Low: "#A8B9A1",
  Medium: "#D9B25F",
  High: "#D98657",
  Critical: "#C05A6E",
};

export function buildWeeklyTrend(tickets) {
  const days = 7;
  const buckets = [];
  const now = new Date();

  for (let i = days - 1; i >= 0; i -= 1) {
    const d = new Date(now);
    d.setHours(0, 0, 0, 0);
    d.setDate(d.getDate() - i);
    buckets.push({
      date: d,
      label: d.toLocaleDateString(undefined, { weekday: "short" }),
      created: 0,
      resolved: 0,
    });
  }

  const indexFor = (value) => {
    if (!value) return -1;
    const d = new Date(value);
    d.setHours(0, 0, 0, 0);
    return buckets.findIndex((b) => b.date.getTime() === d.getTime());
  };

  tickets.forEach((ticket) => {
    const ci = indexFor(ticket.created_at);
    if (ci >= 0) buckets[ci].created += 1;

    if (["Resolved", "Closed"].includes(ticket.status)) {
      const ri = indexFor(ticket.updated_at || ticket.created_at);
      if (ri >= 0) buckets[ri].resolved += 1;
    }
  });

  return {
    labels: buckets.map((b) => b.label),
    created: buckets.map((b) => b.created),
    resolved: buckets.map((b) => b.resolved),
  };
}