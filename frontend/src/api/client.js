import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

let accessTokenMemory = localStorage.getItem("xipra_access_token") || "";

export function setAccessToken(token) {
  accessTokenMemory = token || "";
  if (token) {
    localStorage.setItem("xipra_access_token", token);
  } else {
    localStorage.removeItem("xipra_access_token");
  }
}

export function getAccessToken() {
  return accessTokenMemory;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  if (accessTokenMemory) {
    config.headers.Authorization = `Bearer ${accessTokenMemory}`;
  }
  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (
      error.response?.status === 401 &&
      !original?._retry &&
      !original?.url?.includes("/auth/login/") &&
      !original?.url?.includes("/auth/token/refresh/")
    ) {
      original._retry = true;
      try {
        refreshPromise =
          refreshPromise ||
          axios.post(`${API_BASE_URL}/auth/token/refresh/`, {}, { withCredentials: true });
        const res = await refreshPromise;
        refreshPromise = null;
        if (res.data?.access) {
          setAccessToken(res.data.access);
          original.headers.Authorization = `Bearer ${res.data.access}`;
          return api(original);
        }
      } catch (refreshErr) {
        refreshPromise = null;
        setAccessToken("");
      }
    }
    return Promise.reject(error);
  }
);

export function extractErrorMessage(err, fallback = "Something went wrong.") {
  const payload = err?.response?.data;
  if (payload?.error?.message) {
    const details = payload.error.details;
    if (details && typeof details === "object" && Object.keys(details).length > 0) {
      const firstKey = Object.keys(details)[0];
      const val = Array.isArray(details[firstKey]) ? details[firstKey][0] : details[firstKey];
      return `${payload.error.message} (${firstKey}: ${val})`;
    }
    return payload.error.message;
  }
  return err?.message || fallback;
}
