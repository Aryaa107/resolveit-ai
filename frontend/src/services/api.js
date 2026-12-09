import axios from "axios";

/**
 * Single source of truth for the backend location.
 *
 * The base URL comes from Vite environment configuration so the same build can
 * point at any backend without editing source files:
 *
 *   frontend/.env.development  ->  VITE_API_BASE_URL=http://127.0.0.1:8001/api
 *   frontend/.env.production   ->  VITE_API_BASE_URL=/api   (behind a proxy)
 *
 * Resolution order:
 *   1. VITE_API_BASE_URL if provided
 *   2. Dev server default (http://127.0.0.1:8001/api)
 *   3. Same-origin "/api" for production builds
 */
function resolveBaseUrl() {
  const fromEnv = import.meta.env?.VITE_API_BASE_URL;
  if (fromEnv && String(fromEnv).trim()) {
    return String(fromEnv).trim().replace(/\/+$/, "");
  }
  if (import.meta.env?.DEV) {
    return "http://127.0.0.1:8001/api";
  }
  return "/api";
}

export const API_BASE_URL = resolveBaseUrl();

// Origin without the trailing "/api" — used for the health probe.
export const API_ORIGIN = API_BASE_URL.replace(/\/api\/?$/, "");

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 20000,
});

/** Build a human-readable message from any axios/network failure. */
export function getErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (!error) return fallback;

  // Server responded with an error payload.
  const detail = error.response?.data?.detail;
  if (detail) {
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      // FastAPI validation errors: [{ loc, msg, type }]
      return detail.map((item) => item?.msg || JSON.stringify(item)).join("; ");
    }
    if (typeof detail === "object") {
      return detail.detail || JSON.stringify(detail);
    }
  }

  if (error.response?.status === 401) return "Your session has expired. Please sign in again.";
  if (error.response?.status === 403) return "You do not have permission to perform this action.";
  if (error.response?.status === 404) return "The requested resource was not found.";
  if (error.response?.status >= 500) return "The server encountered an error. Please try again shortly.";

  if (error.code === "ECONNABORTED") return "The request timed out. Please check your connection and retry.";
  if (error.code === "ERR_NETWORK" || !error.response) {
    return `Cannot reach the ResolveIT AI server at ${API_ORIGIN}. Make sure the backend is running.`;
  }

  return fallback;
}

// Attach the JWT to every authenticated request.
api.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Normalise failures and clear stale credentials on 401.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const isAuthEndpoint = String(error.config?.url || "").includes("/auth/login");

    if (status === 401 && !isAuthEndpoint) {
      // Token is no longer valid — drop it so ProtectedRoute redirects to login.
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      sessionStorage.removeItem("user");
    }

    // Surface a friendly message without ever throwing from the interceptor.
    error.userMessage = getErrorMessage(error);
    return Promise.reject(error);
  }
);

/** Probe the backend health endpoint. Returns true when reachable. */
export async function checkBackendHealth() {
  try {
    await axios.get(`${API_ORIGIN}/health`, { timeout: 6000 });
    return true;
  } catch {
    return false;
  }
}

export default api;
