import axios from "axios";

import { API_URL } from "../config";
import { tokenStore } from "./tokenStore";

export const api = axios.create({
  baseURL: API_URL,
  timeout: 15_000,
});

api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // A 401 on a protected call means the token is missing, bad or expired:
    // clear it, and the router sends the user back to /login.
    const isAuthCall = error.config?.url?.startsWith("/auth/");
    if (axios.isAxiosError(error) && error.response?.status === 401 && !isAuthCall) {
      tokenStore.set(null);
    }
    return Promise.reject(error);
  },
);

interface ValidationItem {
  loc?: (string | number)[];
  msg?: string;
}

/** Turn any API or network error into one readable sentence. */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return "Can't reach the server. Check that the API is running.";
    }

    const detail = (error.response.data as { detail?: unknown } | undefined)?.detail;

    if (typeof detail === "string") return detail;

    if (Array.isArray(detail)) {
      // FastAPI validation errors: [{ loc: ["body", "buy", "price"], msg: "..." }]
      return (detail as ValidationItem[])
        .map((item) => {
          const field = item.loc?.[item.loc.length - 1];
          return field && field !== "body" ? `${field}: ${item.msg}` : item.msg;
        })
        .join(" ");
    }

    if (detail && typeof detail === "object" && "message" in detail) {
      return String((detail as { message: unknown }).message);
    }

    return `Request failed (${error.response.status}).`;
  }

  return error instanceof Error ? error.message : "Something went wrong.";
}

/** True for 4xx responses: retrying them won't help. */
export function isClientError(error: unknown): boolean {
  const status = axios.isAxiosError(error) ? error.response?.status : undefined;
  return status !== undefined && status >= 400 && status < 500;
}
