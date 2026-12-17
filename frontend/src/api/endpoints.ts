import { api } from "./client";
import type {
  NewTransaction,
  PnLSummary,
  Price,
  TokenResponse,
  Transaction,
  TransactionPage,
  TransactionQuery,
  Wallet,
} from "./types";

export const queryKeys = {
  balance: ["balance"] as const,
  pnl: ["pnl"] as const,
  transactions: (query?: TransactionQuery) =>
    query ? (["transactions", query] as const) : (["transactions"] as const),
};

export const authApi = {
  login: (email: string, password: string) =>
    api.post<TokenResponse>("/auth/login", { email, password }).then((r) => r.data),

  register: (name: string, email: string, password: string) =>
    api.post("/auth/register", { name, email, password }).then((r) => r.data),
};

export const walletApi = {
  balance: () => api.get<Wallet>("/wallet/balance").then((r) => r.data),
};

export const transactionsApi = {
  list: (query: TransactionQuery) => {
    // Drop empty filters so they aren't sent as "type=" etc.
    const params = Object.fromEntries(
      Object.entries(query).filter(([, value]) => value !== undefined && value !== ""),
    );
    return api.get<TransactionPage>("/transactions", { params }).then((r) => r.data);
  },

  create: (body: NewTransaction) =>
    api.post<Transaction>("/transactions", body).then((r) => r.data),
};

export const pnlApi = {
  get: () => api.get<PnLSummary>("/pnl").then((r) => r.data),
};

export const pricesApi = {
  set: (symbol: string, price: string) =>
    api.put<Price>(`/prices/${encodeURIComponent(symbol)}`, { price }).then((r) => r.data),
};
