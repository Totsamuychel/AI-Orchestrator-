import axios from "axios";

export const api = axios.create({
  baseURL: "/",
  withCredentials: true,
});

export type ServiceStatus = "running" | "stopped" | "error" | "unknown";

export interface Service {
  id: string;
  name: string;
  icon: string;
  repo_url: string | null;
  external_url: string | null;
  status: ServiceStatus;
  detail: string;
  last_log: string;
  checked_at: string;
}

export interface LogLine {
  text: string;
  level: "error" | "warning" | "info" | "default";
}

export interface EnvEntry {
  key: string;
  value: string;
  secret: boolean;
}

export interface HistoryPoint {
  status: string;
  up: number;
  checked_at: string;
}

export const login = (username: string, password: string) =>
  api.post("/api/login", { username, password });

export const logout = () => api.post("/api/logout");

export const getMe = () => api.get("/api/me");

export const getServices = () =>
  api.get<Service[]>("/api/services").then((r) => r.data);

export const getServiceStatus = (id: string) =>
  api.get<Service>(`/api/services/${id}/status`).then((r) => r.data);

export const startService = (id: string) =>
  api.post(`/api/services/${id}/start`).then((r) => r.data);

export const stopService = (id: string) =>
  api.post(`/api/services/${id}/stop`).then((r) => r.data);

export const restartService = (id: string) =>
  api.post(`/api/services/${id}/restart`).then((r) => r.data);

export const getLogs = (id: string, tail = 200) =>
  api
    .get<{ lines: LogLine[] }>(`/api/services/${id}/logs`, { params: { tail } })
    .then((r) => r.data.lines);

export const getConfig = (id: string) =>
  api
    .get<{ env: EnvEntry[] }>(`/api/services/${id}/config`)
    .then((r) => r.data.env);

export const putConfig = (id: string, values: Record<string, string>) =>
  api
    .put<{ env: EnvEntry[] }>(`/api/services/${id}/config`, { values })
    .then((r) => r.data.env);

export const getHistory = (id: string, hours = 24) =>
  api
    .get<{ points: HistoryPoint[] }>(`/api/services/${id}/history`, {
      params: { hours },
    })
    .then((r) => r.data.points);
