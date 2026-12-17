// Money and quantities come from the API as strings so they stay exact.

export type TxType = "deposit" | "withdraw" | "buy" | "sell";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface Wallet {
  balance: string;
  updated_at: string;
}

export interface Transaction {
  id: string;
  type: TxType;
  symbol: string | null;
  quantity: string | null;
  price: string | null;
  amount: string;
  balance_after: string;
  created_at: string;
}

export interface TransactionPage {
  items: Transaction[];
  total: number;
  page: number;
  page_size: number;
}

export type NewTransaction =
  | { type: "deposit" | "withdraw"; amount: string }
  | { type: "buy" | "sell"; symbol: string; quantity: string; price: string };

export interface TransactionQuery {
  page: number;
  page_size: number;
  type?: TxType;
  symbol?: string;
  from?: string; // ISO datetime
  to?: string; // ISO datetime
}

export interface PositionPnL {
  symbol: string;
  quantity: string;
  avg_cost: string;
  current_price: string | null;
  realized_pnl: string;
  unrealized_pnl: string;
  total_pnl: string;
}

export interface PnLSummary {
  method: string;
  realized_pnl: string;
  unrealized_pnl: string;
  total_pnl: string;
  positions: PositionPnL[];
}

export interface Price {
  symbol: string;
  price: string;
  updated_at: string;
}
