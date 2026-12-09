import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  Sparkles,
  Brain,
  Zap,
  FileText,
  Copy,
  Loader2,
  AlertCircle,
  MessageSquare,
  Send,
  ArrowLeft,
} from "lucide-react";
import api from "../services/api";
import "./AiAssistant.css";

export default function AiAssistant() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [description, setDescription] = useState("");
  const [classification, setClassification] = useState(null);
  const [solutions, setSolutions] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("classify");
  const [history, setHistory] = useState([]);

  async function handleClassify() {
    if (!description.trim()) {
      setError(t("aiAssistant.enterDescription"));
      return;
    }

    setLoading(true);
    setError("");
    setClassification(null);

    try {
      const res = await api.post("/ai/classify", { description });
      const result = {
        ...res.data,
        timestamp: new Date().toISOString(),
      };
      setClassification(result);
      setHistory((prev) => [
        { type: "classify", input: description, result, timestamp: result.timestamp },
        ...prev.slice(0, 9),
      ]);
    } catch (err) {
      setError(err.userMessage || t("aiAssistant.classificationFailed"));
    } finally {
      setLoading(false);
    }
  }

  async function handleSuggestSolution() {
    if (!description.trim()) {
      setError(t("aiAssistant.enterDescription"));
      return;
    }

    setLoading(true);
    setError("");
    setSolutions(null);

    try {
      const res = await api.post("/ai/suggest-solution", { description });
      const result = {
        ...res.data,
        timestamp: new Date().toISOString(),
      };
      setSolutions(result);
      setHistory((prev) => [
        { type: "suggest", input: description, result, timestamp: result.timestamp },
        ...prev.slice(0, 9),
      ]);
    } catch (err) {
      setError(err.userMessage || t("aiAssistant.solutionFailed"));
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateTicket() {
    if (!classification) return;

    setLoading(true);
    setError("");

    try {
      await api.post("/tickets", {
        title: `AI Classified: ${classification.category} Issue`,
        description: `**AI Classification:**\nCategory: ${classification.category}\nPriority: ${classification.priority}\nConfidence: ${classification.confidence}%\n\n**Original Description:**\n${description}`,
        category: classification.category,
        priority: classification.priority,
      });
      navigate("/dashboard/tickets");
    } catch (err) {
      setError(err.userMessage || t("aiAssistant.createFailed"));
    } finally {
      setLoading(false);
    }
  }

  function copyToClipboard(text) {
    navigator.clipboard.writeText(text);
  }

  function formatSolution(solution) {
    return typeof solution === "string" ? solution : JSON.stringify(solution, null, 2);
  }

  return (
    <div className="ai-assistant-page">
      <div className="ai-header">
        <button className="back-button" onClick={() => navigate(-1)}>
          <ArrowLeft size={16} /> {t("common.back")}
        </button>
        <div className="ai-header-content">
          <div className="ai-icon">
            <Sparkles size={24} />
          </div>
          <div>
            <h1>{t("aiAssistant.title")}</h1>
            <p>{t("aiAssistant.subtitle")}</p>
          </div>
        </div>
      </div>

      <div className="ai-layout">
        <section className="ai-input-panel">
          <div className="panel-card">
            <div className="panel-head">
              <div className="panel-icon">
                <MessageSquare size={18} />
              </div>
              <div>
                <h2>{t("aiAssistant.incidentDescription")}</h2>
                <p>{t("aiAssistant.inputDescription")}</p>
              </div>
            </div>

            <textarea
              className="incident-input"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={t("aiAssistant.placeholder")}
              rows={6}
            />

            <div className="input-hint">
              <span>{t("aiAssistant.ruleBased")}</span>
              <span className="hint-badge">{t("aiAssistant.keywordMatching")}</span>
            </div>

            <div className="ai-actions">
              <button
                className={`action-btn ${activeTab === "classify" ? "primary" : "secondary"}`}
                onClick={handleClassify}
                disabled={loading || !description.trim()}
              >
                {loading && activeTab === "classify" ? (
                  <>
                    <Loader2 className="spin" size={16} /> {t("aiAssistant.analyzing")}
                  </>
                ) : (
                  <>
                    <Brain size={16} /> {t("aiAssistant.classifyIncident")}
                  </>
                )}
              </button>

              <button
                className={`action-btn ${activeTab === "suggest" ? "primary" : "secondary"}`}
                onClick={handleSuggestSolution}
                disabled={loading || !description.trim()}
              >
                {loading && activeTab === "suggest" ? (
                  <>
                    <Loader2 className="spin" size={16} /> {t("aiAssistant.generating")}
                  </>
                ) : (
                  <>
                    <Zap size={16} /> {t("aiAssistant.suggestSolution")}
                  </>
                )}
              </button>
            </div>

            {error && <div className="ai-error"><AlertCircle size={14} /> {error}</div>}
          </div>

          {history.length > 0 && (
            <div className="panel-card history-panel">
              <div className="panel-head">
                <h2>{t("aiAssistant.recentActivity")}</h2>
              </div>
              <ul className="history-list">
                {history.map((item, i) => (
                  <li key={i} className="history-item">
                    <span className={`history-badge ${item.type}`}>
                      {item.type === "classify" ? <Brain size={12} /> : <Zap size={12} />}
                    </span>
                    <div className="history-content">
                      <span className="history-input">{item.input.slice(0, 80)}...</span>
                      <span className="history-time">
                        {new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="ai-results-panel">
          <div className="panel-card result-card">
            <div className="panel-head">
              <div className="panel-icon mauve">
                <Brain size={18} />
              </div>
              <div>
                <h2>{t("aiAssistant.classificationResult")}</h2>
                <p>{t("aiAssistant.classificationDescription")}</p>
              </div>
            </div>

            {classification ? (
              <div className="classification-result">
                <div className="result-badges">
                  <div className="result-badge">
                    <span className="badge-label">{t("aiAssistant.category")}</span>
                    <span className="badge-value category">{classification.category}</span>
                  </div>
                  <div className="result-badge">
                    <span className="badge-label">{t("aiAssistant.priority")}</span>
                    <span className={`badge-value priority ${classification.priority.toLowerCase()}`}>
                      {classification.priority}
                    </span>
                  </div>
                  <div className="result-badge">
                    <span className="badge-label">{t("aiAssistant.confidence")}</span>
                    <span className="badge-value confidence">{classification.confidence}%</span>
                  </div>
                </div>

                <div className="result-reasoning">
                  <strong>{t("aiAssistant.reasoning")}:</strong>
                  <p>{classification.reasoning || t("aiAssistant.defaultReasoning")}</p>
                </div>

                <div className="result-actions">
                  <button
                    className="action-btn secondary"
                    onClick={() => copyToClipboard(JSON.stringify(classification, null, 2))}
                  >
                    <FileText size={14} /> {t("aiAssistant.copyJson")}
                  </button>
                  <button
                    className="action-btn primary"
                    onClick={handleCreateTicket}
                    disabled={loading}
                  >
                    <Send size={14} /> {t("aiAssistant.createTicket")}
                  </button>
                </div>
              </div>
            ) : (
              <div className="result-empty">
                <Brain size={32} />
                <strong>{t("aiAssistant.noClassification")}</strong>
                <span>{t("aiAssistant.noClassificationHint")}</span>
              </div>
            )}
          </div>

          <div className="panel-card result-card">
            <div className="panel-head">
              <div className="panel-icon rose">
                <Zap size={18} />
              </div>
              <div>
                <h2>{t("aiAssistant.suggestedSolutions")}</h2>
                <p>{t("aiAssistant.solutionsDescription")}</p>
              </div>
            </div>

            {solutions ? (
              <div className="solutions-result">
                <div className="solutions-content">
                  {solutions.solutions && solutions.solutions.length > 0 ? (
                    solutions.solutions.map((solution, i) => (
                      <div key={i} className="solution-item">
                        <div className="solution-header">
                          <span className="solution-number">{t("aiAssistant.solution")} {i + 1}</span>
                          <button
                            className="icon-btn"
                            onClick={() => copyToClipboard(formatSolution(solution))}
                            title={t("aiAssistant.copySolution")}
                          >
                            <Copy size={14} />
                          </button>
                        </div>
                        <pre className="solution-text">{formatSolution(solution)}</pre>
                      </div>
                    ))
                  ) : (
                    <p className="solution-text">{formatSolution(solutions)}</p>
                  )}
                </div>

                <div className="result-actions">
                  <button
                    className="action-btn secondary"
                    onClick={() => copyToClipboard(JSON.stringify(solutions, null, 2))}
                  >
                    <FileText size={14} /> {t("aiAssistant.copyJson")}
                  </button>
                  <button
                    className="action-btn primary"
                    onClick={handleCreateTicket}
                    disabled={loading || !classification}
                  >
                    <Send size={14} /> {t("aiAssistant.createTicketFromClassification")}
                  </button>
                </div>
              </div>
            ) : (
              <div className="result-empty">
                <Zap size={32} />
                <strong>{t("aiAssistant.noSolutions")}</strong>
                <span>{t("aiAssistant.noSolutionsHint")}</span>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}