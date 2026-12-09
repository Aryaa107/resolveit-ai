import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Search, RefreshCw, Ticket as TicketIcon, UserPlus } from "lucide-react";
import api from "../services/api";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import { useFormat } from "../services/format";
import "./Tickets.css";

const STATUSES = ["Open", "Assigned", "In Progress", "Resolved", "Closed"];

export default function Tickets() {
  const { t } = useTranslation();
  const { formatDate } = useFormat();
  const navigate = useNavigate();
  const user = JSON.parse(sessionStorage.getItem("user") || "{}");
  const isAdmin = user.role === "admin";
  const canUpdate = isAdmin || user.role === "support";

  const [tickets, setTickets] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [priorityFilter, setPriorityFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadTickets() {
    setLoading(true);
    setError("");
    try {
      const response = await api.get("/tickets");
      setTickets(response.data);
    } catch (err) {
      setError(err.userMessage || t("tickets.loadError"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTickets();
  }, []);

  const filteredTickets = useMemo(() => {
    return tickets.filter((ticket) => {
      const matchesSearch =
        String(ticket.id).includes(search) ||
        ticket.title.toLowerCase().includes(search.toLowerCase()) ||
        ticket.category.toLowerCase().includes(search.toLowerCase());

      const matchesStatus =
        statusFilter === "All" || ticket.status === statusFilter;

      const matchesPriority =
        priorityFilter === "All" || ticket.priority === priorityFilter;

      return matchesSearch && matchesStatus && matchesPriority;
    });
  }, [tickets, search, statusFilter, priorityFilter]);

  async function updateStatus(ticketId, newStatus) {
    setMessage("");
    setError("");

    try {
      await api.patch(`/tickets/${ticketId}`, {
        status: newStatus,
        note: t("tickets.statusUpdateNote"),
      });
      setMessage(t("tickets.ticketUpdated", { id: ticketId }));
      await loadTickets();
    } catch (err) {
      setError(err.userMessage || t("tickets.updateFailed"));
    }
  }

  async function assignTicket(ticketId) {
    const enteredId = window.prompt(t("tickets.enterAgentId"));

    if (enteredId === null) return;

    const supportUserId = Number(enteredId);

    if (!Number.isInteger(supportUserId) || supportUserId <= 0) {
      setError(t("tickets.invalidAgentId"));
      return;
    }

    setMessage("");
    setError("");

    try {
      await api.post(`/tickets/${ticketId}/assign`, {
        support_user_id: supportUserId
      });
      setMessage(t("tickets.ticketAssigned", { id: ticketId }));
      await loadTickets();
    } catch (err) {
      setError(err.userMessage || t("tickets.assignFailed"));
    }
  }

  return (
    <div className="tickets-page">
      <div className="tickets-heading">
        <div>
          <span className="page-eyebrow">{t("tickets.incidentManagement")}</span>
          <h1>{user.role === "employee" ? t("tickets.myTickets") : t("tickets.allTickets")}</h1>
          <p>{t("tickets.trackManageResolve")}</p>
        </div>

        <div className="tickets-actions">
          <button className="refresh-button" onClick={loadTickets}>
            <RefreshCw size={16} /> {t("common.refresh")}
          </button>
          <button className="create-button" onClick={() => navigate("/dashboard/create-ticket")}>
            <TicketIcon size={16} /> {t("dashboard.createTicket")}
          </button>
        </div>
      </div>

      <div className="ticket-summary">
        <div className="ticket-summary-icon"><TicketIcon size={21} /></div>
        <div>
          <strong>{tickets.length}</strong>
          <span>{user.role === "employee" ? t("tickets.ticketsSubmitted") : t("tickets.totalTickets")}</span>
        </div>
      </div>

      {message && <div className="ticket-message">{message}</div>}
      {error && <div className="ticket-error">{error}</div>}

      <div className="ticket-filters">
        <div className="ticket-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("tickets.searchPlaceholder")}
          />
        </div>

        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="All">{t("tickets.allStatuses")}</option>
          {STATUSES.map((status) => <option key={status}>{status}</option>)}
        </select>

        <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
          <option value="All">{t("tickets.allPriorities")}</option>
          {["Low", "Medium", "High", "Critical"].map((priority) => (
            <option key={priority}>{priority}</option>
          ))}
        </select>
      </div>

      <div className="tickets-table-wrapper">
        {loading ? (
          <div className="tickets-empty">{t("tickets.loading")}</div>
        ) : filteredTickets.length === 0 ? (
          <div className="tickets-empty">
            <TicketIcon size={32} />
            <strong>{t("tickets.noTicketsFound")}</strong>
            <span>{t("tickets.noTicketsHint")}</span>
          </div>
        ) : (
          <table className="tickets-table">
            <thead>
              <tr>
                <th>{t("tickets.table.ticket")}</th>
                <th>{t("tickets.table.category")}</th>
                <th>{t("tickets.table.priority")}</th>
                <th>{t("tickets.table.status")}</th>
                <th>{t("tickets.table.created")}</th>
                {canUpdate && <th>{t("tickets.table.actions")}</th>}
              </tr>
            </thead>
            <tbody>
              {filteredTickets.map((ticket) => (
                <tr key={ticket.id}>
                  <td>
                    <button className="ticket-link" onClick={() => navigate(`/dashboard/tickets/${ticket.id}`)}>
                      <strong>#{ticket.id}</strong>
                      <span className="ticket-title">{ticket.title}</span>
                    </button>
                  </td>
                  <td>{ticket.category}</td>
                  <td>
                    <PriorityBadge priority={ticket.priority} />
                  </td>
                  <td>
                    <StatusBadge status={ticket.status} />
                  </td>
                  <td className="ticket-date">{formatDate(ticket.created_at)}</td>
                  {canUpdate && (
                    <td>
                      <div className="ticket-actions">
                        <select
                          value={ticket.status}
                          onChange={(e) => updateStatus(ticket.id, e.target.value)}
                          aria-label={t("tickets.updateStatus", { id: ticket.id })}
                        >
                          {STATUSES.map((status) => (
                            <option key={status}>{status}</option>
                          ))}
                        </select>

                        {isAdmin && (
                          <button
                            className="assign-button"
                            onClick={() => assignTicket(ticket.id)}
                            title={t("tickets.assignAgent")}
                          >
                            <UserPlus size={16} />
                          </button>
                        )}
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <p className="ticket-count">
        {t("tickets.showing", { count: filteredTickets.length, total: tickets.length })}
      </p>
    </div>
  );
}