import axios from "axios";

export const AUTH_STORAGE_KEY = "agronex_auth_session";

const DEFAULT_LOCAL_API_URL = "http://127.0.0.1:8000/api/v1";

function resolveApiBaseUrl() {
  const configured = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
  if (configured) {
    return configured.endsWith("/api/v1") ? configured : `${configured}/api/v1`;
  }
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host !== "localhost" && host !== "127.0.0.1") {
      // On deployed Vercel/production builds without VITE_API_BASE_URL, use same-origin /api/v1 rewrite
      return "/api/v1";
    }
  }
  return DEFAULT_LOCAL_API_URL;
}

const API_BASE_URL = resolveApiBaseUrl();

export function getStoredSession() {
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setStoredSession(session) {
  if (!session) {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
    return;
  }
  window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
}

/**
 * Single centralized Axios instance for all real backend API communication.
 */
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const session = getStoredSession();
  config.headers = config.headers || {};
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  if (typeof FormData !== "undefined" && config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status ?? null;
    const isNetworkError = !error?.response;
    const errorBody = error?.response?.data?.error;
    const detailText = Array.isArray(errorBody?.details)
      ? errorBody.details
          .map((d) => `${d.field?.replace(/^body\./, "")}: ${d.message}`)
          .join("; ")
      : null;

    let message =
      detailText ||
      errorBody?.message ||
      error?.response?.data?.detail ||
      error?.message ||
      "Unable to reach AGRONEX API";

    if (isNetworkError && (error?.code === "ECONNABORTED" || error?.code === "ETIMEDOUT")) {
      message = `Request timed out while contacting the AGRONEX backend (${API_BASE_URL}).`;
    } else if (isNetworkError && error?.code !== "ERR_CANCELED") {
      message = `Network error: unable to reach the AGRONEX backend API (${API_BASE_URL}).`;
    }

    if (status === 401 && typeof window !== "undefined") {
      setStoredSession(null);
      window.dispatchEvent(new CustomEvent("agronex:unauthorized"));
    }

    const normalizedError = new Error(message);
    normalizedError.status = status;
    normalizedError.isNetworkError = isNetworkError;
    normalizedError.code = errorBody?.code || error?.code || null;
    normalizedError.details = errorBody?.details || null;
    return Promise.reject(normalizedError);
  },
);
