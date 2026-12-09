import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Send, ArrowLeft } from "lucide-react";
import api from "../services/api";
import "./CreateTicket.css";

export default function CreateTicket() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    description: "",
    category: "General",
    priority: "Medium"
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      await api.post("/tickets", form);
      navigate("/dashboard/tickets");
    } catch (err) {
      setError(err.userMessage || t("createTicket.error"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="create-ticket-page">
      <button className="back-button" onClick={() => navigate(-1)}>
        <ArrowLeft size={16} /> {t("common.back")}
      </button>

      <div className="create-ticket-heading">
        <span className="page-eyebrow">{t("createTicket.incidentManagement")}</span>
        <h1>{t("createTicket.title")}</h1>
        <p>{t("createTicket.subtitle")}</p>
      </div>

      <form className="create-ticket-form" onSubmit={handleSubmit}>
        {error && <div className="ticket-error">{error}</div>}

        <label>
          {t("createTicket.issueTitle")}
          <input
            name="title"
            value={form.title}
            onChange={handleChange}
            placeholder={t("createTicket.titlePlaceholder")}
            minLength={3}
            maxLength={150}
            required
          />
        </label>

        <label>
          {t("createTicket.descriptionLabel")}
          <textarea
            name="description"
            value={form.description}
            onChange={handleChange}
            placeholder={t("createTicket.descriptionPlaceholder")}
            minLength={5}
            rows={6}
            required
          />
        </label>

        <div className="create-ticket-row">
          <label>
            {t("createTicket.category")}
            <select name="category" value={form.category} onChange={handleChange}>
              {[
                { value: "General", label: t("createTicket.categories.general") },
                { value: "Hardware", label: t("createTicket.categories.hardware") },
                { value: "Software", label: t("createTicket.categories.software") },
                { value: "Network", label: t("createTicket.categories.network") },
                { value: "Security", label: t("createTicket.categories.security") },
                { value: "Access", label: t("createTicket.categories.access") },
              ].map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </select>
          </label>

          <label>
            {t("createTicket.priority")}
            <select name="priority" value={form.priority} onChange={handleChange}>
              {[
                { value: "Low", label: t("createTicket.priorities.low") },
                { value: "Medium", label: t("createTicket.priorities.medium") },
                { value: "High", label: t("createTicket.priorities.high") },
                { value: "Critical", label: t("createTicket.priorities.critical") },
              ].map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </select>
          </label>
        </div>

        <button className="submit-ticket-button" type="submit" disabled={loading}>
          <Send size={16} />
          {loading ? t("createTicket.submitting") : t("createTicket.submitButton")}
        </button>
      </form>
    </div>
  );
}