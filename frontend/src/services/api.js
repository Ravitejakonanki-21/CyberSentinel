// services/api.js — Axios API client with JWT interceptors
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const PREFIX  = `${API_URL}/api/v1`;

const api = axios.create({ baseURL: PREFIX, timeout: 15000 });

// Attach access token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config;
    if (err.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post(`${PREFIX}/auth/refresh`, { refresh_token: refresh });
          const newToken = data.data.access_token;
          localStorage.setItem("access_token", newToken);
          original.headers.Authorization = `Bearer ${newToken}`;
          return api(original);
        } catch {
          localStorage.clear();
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(err);
  }
);

// ── Auth ──────────────────────────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post("/auth/register", data),
  login:    (data) => api.post("/auth/login",    data),
  refresh:  (rt)   => api.post("/auth/refresh",  { refresh_token: rt }),
  me:       ()     => api.get("/auth/me"),
  logout:   (rt)   => api.post("/auth/logout",   { refresh_token: rt }),
};

// ── Threats ───────────────────────────────────────────────────────────────────
export const threatsAPI = {
  list:   (params) => api.get("/threats/",          { params }),
  scan:   (data)   => api.post("/threats/scan",      data),
  get:    (id)     => api.get(`/threats/${id}`),
  delete: (id)     => api.delete(`/threats/${id}`),
};

// ── Analytics ─────────────────────────────────────────────────────────────────
export const analyticsAPI = {
  summary:   ()       => api.get("/analytics/summary"),
  trends:    (days)   => api.get("/analytics/trends",     { params: { days } }),
  anomalies: (limit)  => api.get("/analytics/anomalies",  { params: { limit } }),
  riskMap:   ()       => api.get("/analytics/risk-map"),
  byCountry: ()       => api.get("/analytics/by-country"),
};

// ── Reports ───────────────────────────────────────────────────────────────────
export const reportsAPI = {
  generate: (data) => api.post("/reports/generate", data),
  list:     ()     => api.get("/reports/"),
  download: (id)   => `${PREFIX}/reports/${id}/download`,
  delete:   (id)   => api.delete(`/reports/${id}`),
};

export default api;
