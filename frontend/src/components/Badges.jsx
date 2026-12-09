import { useTranslation } from "react-i18next";
import "./Badges.css";

const PRIORITY_MAP = {
  low: { cls: "low", label: "badges.priorities.low" },
  medium: { cls: "medium", label: "badges.priorities.medium" },
  high: { cls: "high", label: "badges.priorities.high" },
  critical: { cls: "critical", label: "badges.priorities.critical" },
};

const STATUS_MAP = {
  open: "open",
  assigned: "assigned",
  "in progress": "in-progress",
  in_progress: "in-progress",
  resolved: "resolved",
  closed: "closed",
};

export function PriorityBadge({ priority }) {
  const { t } = useTranslation();
  const key = String(priority || "").toLowerCase();
  const meta = PRIORITY_MAP[key] || { cls: "medium", label: priority };
  return (
    <span className={`pill badge-priority ${meta.cls}`}>
      <span className="badge-dot" />
      {typeof meta.label === "string" && meta.label.startsWith("badges.") ? t(meta.label) : meta.label}
    </span>
  );
}

export function StatusBadge({ status }) {
  const { t } = useTranslation();
  const key = String(status || "").toLowerCase();
  const cls = STATUS_MAP[key] || "open";
  const labelKey = `badges.statuses.${cls}`;
  return <span className={`pill badge-status ${cls}`}>{t(labelKey)}</span>;
}