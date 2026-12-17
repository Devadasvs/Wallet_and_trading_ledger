import { CURRENCY } from "../config";

const moneyFormat = new Intl.NumberFormat(undefined, {
  style: "currency",
  currency: CURRENCY,
});

const wholeMoneyFormat = new Intl.NumberFormat(undefined, {
  style: "currency",
  currency: CURRENCY,
  maximumFractionDigits: 0,
});

const quantityFormat = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 8,
});

const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

export function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return moneyFormat.format(Number(value));
}

/** Money with an explicit + for gains, for P&L figures. */
export function formatPnl(value: string | number): string {
  const n = Number(value);
  return `${n > 0 ? "+" : ""}${formatMoney(n)}`;
}

/** Short money for chart axes: no cents. */
export function formatAxisMoney(value: number): string {
  return wholeMoneyFormat.format(value);
}

export function formatQuantity(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return quantityFormat.format(Number(value));
}

export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}

export type Tone = "profit" | "loss" | "neutral";

export function pnlTone(value: string | number): Tone {
  const n = Number(value);
  if (n > 0) return "profit";
  if (n < 0) return "loss";
  return "neutral";
}

/** A positive decimal like "10", "0.5" or "182.25". */
export function isPositiveDecimal(value: string): boolean {
  return /^\d+(\.\d+)?$/.test(value.trim()) && Number(value) > 0;
}
