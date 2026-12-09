import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft,
  Ticket,
  User,
  Calendar,
  Tag,
  Loader2,
  AlertCircle,
  RefreshCw,
  UserPlus,
  CheckCircle2,
  Clock,
  History,
} from "lucide-react";
import api from "../services/api";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import { useFormat } from "../services/format";
import "./TicketDetail.css";

const STATUSES = ["Open", "Assigned", "In Progress", "Resolved", "Closed"];

export default function TicketDetail() {
  const { t } = useTranslation();
  const { formatDateTime, relativeTime } = useFormat();
  const { id } = useParams();
  const navigate = useNavigate();
  const user = JSON.parse(sessionStorage.getItem("user") || "{}");
  const isAdmin = user.role === "admin";
  const canUpdate = isAdmin || user.role === "support";

  const [ticket, setTicket] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updating, setUpdating] = useState(false);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get(`/tickets/${id}`);
      setTicket(res.data);
      setHistory(res.data.history || []);
    } catch (err) {
      setError(err.userMessage || t("ticketDetail.error"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  async function updateStatus(newStatus) {
    if (!canUpdate) return;

    setUpdating(true);
    setError("");

    try {
      await api.patch(`/tickets/${id}`, {
        status: newStatus,
        note: t("ticketDetail.statusUpdateNote", { status: newStatus }),
      });
      await load();
    } catch (err) {
      setError(err.userMessage || t("ticketDetail.updateFailed"));
    } finally {
      setUpdating(false);
    }
  }

  async function assignTicket() {
    const enteredId = window.prompt(t("tickets.enterAgentId"));
    if (enteredId === null) return;

    const supportUserId = Number(enteredId);
    if (!Number.isInteger(supportUserId) || supportUserId <= 0) {
      setError(t("tickets.invalidAgentId"));
      return;
    }

    setUpdating(true);
    setError("");

    try {
      await api.post(`/tickets/${id}/assign`, { support_user_id: supportUserId });
      await load();
    } catch (err) {
      setError(err.userMessage || t("tickets.assignFailed"));
    } finally {
      setUpdating(false);
    }
  }

  if (loading) {
    return (
      <div className="ticket-detail-page">
        <div className="ticket-loading">
          <Loader2 className="spin" size={24} />
          <span>{t("ticketDetail.loading")}</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="ticket-detail-page">
        <div className="ticket-error-state">
          <AlertCircle size={32} />
          <strong>{error}</strong>
          <button className="retry-btn" onClick={load}>
            <RefreshCw size={16} /> {t("common.tryAgain")}
          </button>
          <button className="back-btn" onClick={() => navigate(-1)}>
            <ArrowLeft size={16} /> {t("ticketDetail.backToTickets")}
          </button>
        </div>
      </div>
    );
  }

  if (!ticket) {
    return (
      <div className="ticket-detail-page">
        <div className="ticket-error-state">
          <AlertCircle size={32} />
          <strong>{t("ticketDetail.notFound")}</strong>
          <button className="back-btn" onClick={() => navigate(-1)}>
            <ArrowLeft size={16} /> {t("ticketDetail.backToTickets")}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="ticket-detail-page">
      <div className="ticket-header">
        <button className="back-button" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div>
          <span className="page-eyebrow">{t("ticketDetail.incidentManagement")}</span>
          <h1>Ticket #{ticket.id}</h1>
          <p>{ticket.title}</p>
        </div>
      </div>

      <div className="ticket-content">
        <section className="ticket-main">
          <div className="ticket-info-card">
            <div className="ticket-info-header">
              <div className="ticket-id-badge">
                <Ticket size={18} />
                <span>#{ticket.id}</span>
              </div>
              <div className="ticket-badges">
                <PriorityBadge priority={ticket.priority} />
                <StatusBadge status={ticket.status} />
              </div>
            </div>

            <div className="ticket-description">
              <h3>{t("ticketDetail.description")}</h3>
              <p>{ticket.description}</p>
            </div>

            <div className="ticket-meta">
              <div className="meta-item">
                <div className="meta-icon"><Tag size={16} /></div>
                <div>
                  <span className="meta-label">{t("ticketDetail.category")}</span>
                  <span className="meta-value">{ticket.category}</span>
                </div>
              </div>
              <div className="meta-item">
                <div className="meta-icon"><User size={16} /></div>
                <div>
                  <span className="meta-label">{t("ticketDetail.createdBy")}</span>
                  <span className="meta-value">{ticket.creator_name || "Unknown"}</span>
                </div>
              </div>
              <div className="meta-item">
                <div className="meta-icon"><Calendar size={16} /></div>
                <div>
                  <span className="meta-label">{t("ticketDetail.created")}</span>
                  <span className="meta-value">{formatDateTime(ticket.created_at)}</span>
                </div>
              </div>
              <div className="meta-item">
                <div className="meta-icon"><Clock size={16} /></div>
                <div>
                  <span className="meta-label">{t("ticketDetail.updated")}</span>
                  <span className="meta-value">{formatDateTime(ticket.updated_at)}</span>
                </div>
              </div>
              {ticket.assigned_to_name && (
                <div className="meta-item">
                  <div className="meta-icon"><UserPlus size={16} /></div>
                  <div>
                    <span className="meta-label">{t("ticketDetail.assignedTo")}</span>
                    <span className="meta-value">{ticket.assigned_to_name}</span>
                  </div>
                </div>
              )}
              {ticket.assigned_at && (
                <div className="meta-item">
                  <div className="meta-icon"><Calendar size={16} /></div>
                  <div>
                    <span className="meta-label">{t("ticketDetail.assignedAt")}</span>
                    <span className="meta-value">{formatDateTime(ticket.assigned_at)}</span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        <aside className="ticket-sidebar">
          {canUpdate && (
            <div className="ticket-actions-card">
              <h3>{t("ticketDetail.actions")}</h3>
              <div className="action-group">
                <label>{t("ticketDetail.updateStatus")}</label>
                <select
                  value={ticket.status}
                  onChange={(e) => updateStatus(e.target.value)}
                  disabled={updating}
                >
                  {STATUSES.map((status) => (
                    <option key={status}>{status}</option>
                  ))}
                </select>
              </div>
              {isAdmin && (
                <button
                  className="assign-btn"
                  onClick={assignTicket}
                  disabled={updating || !!ticket.assigned_to_name}
                >
                  {updating ? (
                    <> <Loader2 className="spin" size={16} /> {t("ticketDetail.assigning")} </>
                  ) : ticket.assigned_to_name ? (
                    <> <CheckCircle2 size={16} /> {t("ticketDetail.alreadyAssigned")} </>
                  ) : (
                    <> <UserPlus size={16} /> {t("ticketDetail.assignAgent")} </>
                  )}
                </button>
              )}
              {error && <div className="action-error"><AlertCircle size={14} /> {error}</div>}
            </div>
          )}

          <div className="ticket-summary-card">
            <h3>{t("ticketDetail.summary")}</h3>
            <ul className="summary-list">
              <li>
                <span>{t("ticketDetail.priority")}</span>
                <PriorityBadge priority={ticket.priority} />
              </li>
              <li>
                <span>{t("ticketDetail.status")}</span>
                <StatusBadge status={ticket.status} />
              </li>
              <li>
                <span>{t("ticketDetail.category")}</span>
                <strong>{ticket.category}</strong>
              </li>
              <li>
                <span>{t("ticketDetail.created")}</span>
                <strong>{relativeTime(ticket.created_at)}</strong>
              </li>
              <li>
                <span>{t("ticketDetail.lastUpdated")}</span>
                <strong>{relativeTime(ticket.updated_at)}</strong>
              </li>
            </ul>
          </div>
        </aside>
      </div>

      <section className="ticket-history">
        <div className="history-header">
          <div>
            <h2>{t("ticketDetail.activityHistory")}</h2>
            <p>{t("ticketDetail.historyDescription")}</p>
          </div>
        </div>

        <div className="history-timeline">
          {history.length ? (
            history.map((event, index) => (
              <div key={event.id} className="history-item">
                <div className="history-marker">
                  <span className={`history-dot ${event.event_type.toLowerCase().replace(/\s+/g, "-")}`} />
                  {index < history.length - 1 && <span className="history-line" />}
                </div>
                <div className="history-content">
                  <div className="history-event">
                    <strong>{event.event_type}</strong>
                    <span className="history-time">{relativeTime(event.created_at)}</span>
                  </div>
                  <div className="history-details">
                    {event.old_value && <span>{t("ticketDetail.from")}: <strong>{event.old_value}</strong></span>}
                    {event.new_value && <span>{t("ticketDetail.to")}: <strong>{event.new_value}</strong></span>}
                    {event.user_name && <span>{t("dashboard.by")} <strong>{event.user_name}</strong></span>}
                  </div>
                  {event.note && <p className="history-note">{event.note}</p>}
                </div>
              </div>
            ))
          ) : (
            <div className="history-empty">
              <History size={32} />
              <strong>{t("ticketDetail.noHistory")}</strong>
              <span>{t("ticketDetail.noHistoryHint")}</span>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}