import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft,
  ClipboardList,
  UserPlus,
  User,
  CheckCircle2,
  Loader2,
  AlertCircle,
  Clock,
  Tag,
  RefreshCw,
} from "lucide-react";
import api from "../services/api";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import { useFormat } from "../services/format";
import "./Assignments.css";

export default function Assignments() {
  const { t } = useTranslation();
  const { relativeTime } = useFormat();
  const navigate = useNavigate();
  const user = JSON.parse(sessionStorage.getItem("user") || "{}");
  const isAdmin = user.role === "admin";

  const [tickets, setTickets] = useState([]);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [assigningId, setAssigningId] = useState(null);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [ticketsRes, agentsRes] = await Promise.all([
        api.get("/tickets"),
        isAdmin ? api.get("/tickets/agents") : Promise.resolve({ data: [] }),
      ]);
      setTickets(ticketsRes.data);
      setAgents(agentsRes.data);
    } catch (err) {
      setError(err.userMessage || t("assignments.loadError"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const unassignedTickets = tickets.filter(t => !t.assigned_to_name && t.status !== "Closed");
  const assignedTickets = tickets.filter(t => t.assigned_to_name);

  async function assignTicket(ticketId) {
    const enteredId = window.prompt(t("assignments.enterAgentId"));
    if (enteredId === null) return;

    const supportUserId = Number(enteredId);
    if (!Number.isInteger(supportUserId) || supportUserId <= 0) {
      setError(t("assignments.invalidAgentId"));
      return;
    }

    if (isAdmin && !agents.some(a => a.id === supportUserId)) {
      setError(t("assignments.invalidAgent"));
      return;
    }

    setAssigningId(ticketId);
    setMessage("");
    setError("");

    try {
      await api.post(`/tickets/${ticketId}/assign`, { support_user_id: supportUserId });
      setMessage(t("assignments.assignedSuccessfully", { id: ticketId }));
      await load();
    } catch (err) {
      setError(err.userMessage || t("assignments.assignFailed"));
    } finally {
      setAssigningId(null);
    }
  }

  return (
    <div className="assignments-page">
      <div className="assignments-header">
        <button className="back-button" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div>
          <span className="page-eyebrow">{t("assignments.ticketAssignments")}</span>
          <h1>{t("assignments.title")}</h1>
          <p>{t("assignments.subtitle")}</p>
        </div>
        <button className="refresh-btn" onClick={load} disabled={loading}>
          <RefreshCw size={16} /> {t("common.refresh")}
        </button>
      </div>

      {error && <div className="assignments-error"><AlertCircle size={16} /> {error}</div>}
      {message && <div className="assignments-message"><CheckCircle2 size={16} /> {message}</div>}

      <div className="assignments-stats">
        <div className="stat-card">
          <div className="stat-icon unassigned"><ClipboardList size={20} /></div>
          <div>
            <strong>{unassignedTickets.length}</strong>
            <span>{t("assignments.stats.unassignedTickets")}</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon assigned"><CheckCircle2 size={20} /></div>
          <div>
            <strong>{assignedTickets.length}</strong>
            <span>{t("assignments.stats.assignedTickets")}</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon agents"><UserPlus size={20} /></div>
          <div>
            <strong>{agents.length}</strong>
            <span>{t("assignments.stats.availableAgents")}</span>
          </div>
        </div>
      </div>

      {isAdmin && agents.length > 0 && (
        <section className="assignments-panel">
          <div className="panel-header">
            <h2>{t("assignments.availableAgents")}</h2>
            <p>{t("assignments.agentsDescription")}</p>
          </div>
          <div className="agents-grid">
            {agents.map((agent) => (
              <div key={agent.id} className="agent-card">
                <div className="agent-avatar">
                  {agent.name.charAt(0).toUpperCase()}
                </div>
                <div className="agent-info">
                  <strong>{agent.name}</strong>
                  <span>{agent.email}</span>
                </div>
                <span className="agent-role">{t("sidebar.supportAgent")}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="assignments-panel">
        <div className="panel-header">
          <div>
            <h2>{t("assignments.unassignedTickets")}</h2>
            <p>{t("assignments.waitingForAssignment", { count: unassignedTickets.length })}</p>
          </div>
        </div>

        {loading ? (
          <div className="assignments-loading">
            <Loader2 className="spin" size={24} />
            <span>{t("assignments.loading")}</span>
          </div>
        ) : unassignedTickets.length === 0 ? (
          <div className="assignments-empty">
            <CheckCircle2 size={32} />
            <strong>{t("assignments.allCaughtUp")}</strong>
            <span>{t("assignments.noUnassigned")}</span>
          </div>
        ) : (
          <div className="tickets-list">
            {unassignedTickets.map((ticket) => (
              <article key={ticket.id} className="ticket-row">
                <div className="ticket-main">
                  <div className="ticket-id">
                    <strong>#{ticket.id}</strong>
                    <span>{ticket.title}</span>
                  </div>
                  <div className="ticket-meta">
                    <PriorityBadge priority={ticket.priority} />
                    <StatusBadge status={ticket.status} />
                    <span className="ticket-category">{ticket.category}</span>
                  </div>
                  <div className="ticket-details">
                    <span><Tag size={12} /> {ticket.category}</span>
                    <span><Clock size={12} /> {relativeTime(ticket.created_at)}</span>
                    <span><User size={12} /> {ticket.creator_name || "Unknown"}</span>
                  </div>
                </div>
                {isAdmin && (
                  <button
                    className="assign-btn"
                    onClick={() => assignTicket(ticket.id)}
                    disabled={assigningId === ticket.id}
                  >
                    {assigningId === ticket.id ? (
                      <> <Loader2 className="spin" size={14} /> {t("assignments.assigning")} </>
                    ) : (
                      <> <UserPlus size={14} /> {t("assignments.assign")} </>
                    )}
                  </button>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      {assignedTickets.length > 0 && (
        <section className="assignments-panel">
          <div className="panel-header">
            <div>
              <h2>{t("assignments.assignedTickets")}</h2>
              <p>{t("assignments.currentlyAssigned", { count: assignedTickets.length })}</p>
            </div>
          </div>
          <div className="tickets-list">
            {assignedTickets.map((ticket) => (
              <article key={ticket.id} className="ticket-row">
                <div className="ticket-main">
                  <div className="ticket-id">
                    <strong>#{ticket.id}</strong>
                    <span>{ticket.title}</span>
                  </div>
                  <div className="ticket-meta">
                    <PriorityBadge priority={ticket.priority} />
                    <StatusBadge status={ticket.status} />
                    <span className="ticket-category">{ticket.category}</span>
                  </div>
                  <div className="ticket-details">
                    <span><User size={12} /> {t("assignments.assignedTo")}: {ticket.assigned_to_name}</span>
                    <span><Clock size={12} /> {relativeTime(ticket.assigned_at)}</span>
                    <span><Tag size={12} /> {ticket.category}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}