import axios from "axios";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
const api = axios.create({ baseURL: API });

export const tokens = {
  get access() { return localStorage.getItem("access"); },
  get refresh() { return localStorage.getItem("refresh"); },
  set(a, r) { localStorage.setItem("access", a); if (r) localStorage.setItem("refresh", r); },
  clear() { localStorage.removeItem("access"); localStorage.removeItem("refresh"); },
};

api.interceptors.request.use((config) => {
  if (tokens.access) config.headers.Authorization = `Bearer ${tokens.access}`;
  return config;
});

let refreshing = null;
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    const isAuthEndpoint = ["/auth/login/", "/auth/register/", "/auth/refresh/"].some((p) =>
      original?.url?.includes(p)
    );
    if (error.response?.status === 401 && tokens.refresh && original && !original._retry && !isAuthEndpoint) {
      original._retry = true;
      refreshing = refreshing || axios.post(`${API}/auth/refresh/`, { refresh: tokens.refresh });
      try {
        const { data } = await refreshing;
        tokens.set(data.access, data.refresh);
        original.headers = original.headers || {};
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        tokens.clear();
        window.location.href = "/login";
      } finally {
        refreshing = null;
      }
    }
    return Promise.reject(error);
  }
);

/** Turn a DRF error response into one readable sentence. */
export function errorText(err) {
  const d = err?.response?.data;
  if (!d) return "Cannot reach the server. Is the backend running?";
  if (typeof d === "string") return "The server returned an error. Check the backend terminal.";
  if (d.detail) return String(d.detail);
  return Object.entries(d)
    .map(([k, v]) => `${k === "non_field_errors" ? "" : k + ": "}${Array.isArray(v) ? v.join(" ") : v}`)
    .join(" | ");
}

export const money = (v) => `৳${Number(v).toLocaleString("en-BD", { maximumFractionDigits: 0 })}`;
export default api;
