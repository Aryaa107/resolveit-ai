import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  ArrowLeft,
  Bell,
  CheckCircle2,
  Loader2,
  AlertCircle,
  X,
  MessageSquare,
  User,
} from "lucide-react";
import api from "../services/api";
import { useFormat } from "../services/format";
import "./Notifications.css";

export default function Notifications() {
  const { t } = useTranslation();
  const { relativeTime } = useFormat();
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/tickets/activity");
      const activity = res.data;
      const mapped = activity.map((event) => ({
        id: event.id,
        type: event.event_type,
        ticketId: event.ticket_id,
        ticketTitle: event.ticket_title,
        userName: event.user_name,
        timestamp: event.created_at,
        note: event.note,
        read: false,
      }));
      setNotifications(mapped);
      setUnreadCount(mapped.length);
      sessionStorage.setItem("seen_activity", String(mapped.length));
    } catch (err) {
      setError(err.userMessage || t("notifications.error"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  function markAsRead(id) {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, read: true } : n))
    );
    setUnreadCount((prev) => Math.max(0, prev - 1));
  }

  function markAllAsRead() {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
    setUnreadCount(0);
    sessionStorage.setItem("seen_activity", String(notifications.length));
  }

  function dismissNotification(id) {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
    setUnreadCount((prev) => Math.max(0, prev - 1));
  }

  function getIcon(type) {
    switch (type) {
      case "Created":
        return <MessageSquare size={16} />;
      case "Ticket Assigned":
        return <User size={16} />;
      case "Status Updated":
        return <CheckCircle2 size={16} />;
      default:
        return <Bell size={16} />;
    }
  }

  function getIconClass(type) {
    switch (type) {
      case "Created":
        return "created";
      case "Ticket Assigned":
        return "assigned";
      case "Status Updated":
        return "updated";
      default:
        return "default";
    }
  }

  return (
    <div className="notifications-page">
      <div className="notifications-header">
        <button className="back-button" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div>
          <span className="page-eyebrow">{t("notifications.title").toUpperCase()}</span>
          <h1>{t("notifications.title")}</h1>
          <p>{t("notifications.subtitle")}</p>
        </div>
        {unreadCount > 0 && (
          <button className="mark-all-read" onClick={markAllAsRead}>
            <CheckCircle2 size={14} /> {t("notifications.markAllRead")}
          </button>
        )}
      </div>

      {error && <div className="notifications-error"><AlertCircle size={16} /> {error}</div>}

      <div className="notifications-list">
        {loading ? (
          <div className="notifications-loading">
            <Loader2 className="spin" size={24} />
            <span>{t("notifications.loading")}</span>
          </div>
        ) : notifications.length === 0 ? (
          <div className="notifications-empty">
            <Bell size={48} />
            <strong>{t("notifications.noNotifications")}</strong>
            <span>{t("notifications.allCaughtUp")}</span>
          </div>
        ) : (
          notifications.map((notification) => (
            <article
              key={notification.id}
              className={`notification-item ${!notification.read ? "unread" : ""}`}
              onClick={() => !notification.read && markAsRead(notification.id)}
            >
              <div className={`notification-icon ${getIconClass(notification.type)}`}>
                {getIcon(notification.type)}
              </div>
              <div className="notification-content">
                <div className="notification-header">
                  <strong>{t(`notifications.types.${notification.type.toLowerCase().replace(/\s+/g, "")}`) || notification.type}</strong>
                  <span className="notification-time">{relativeTime(notification.timestamp)}</span>
                </div>
                <div className="notification-body">
                  <span className="ticket-ref">{t("notifications.ticket")} #{notification.ticketId}</span>
                  {notification.ticketTitle && (
                    <span className="ticket-title">{notification.ticketTitle}</span>
                  )}
                </div>
                {notification.userName && (
                  <div className="notification-meta">
                    <User size={12} />
                    <span>{notification.userName}</span>
                  </div>
                )}
                {notification.note && (
                  <div className="notification-note">{notification.note}</div>
                )}
              </div>
              {!notification.read && (
                <div className="notification-unread-dot" onClick={(e) => { e.stopPropagation(); markAsRead(notification.id); }} />
              )}
              <button
                className="notification-dismiss"
                onClick={(e) => { e.stopPropagation(); dismissNotification(notification.id); }}
                aria-label={t("notifications.dismiss")}
              >
                <X size={14} />
              </button>
            </article>
          ))
        )}
      </div>
    </div>
  );
}