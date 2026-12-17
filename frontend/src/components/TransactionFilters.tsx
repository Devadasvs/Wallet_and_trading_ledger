import { useEffect, useState, type FormEvent } from "react";

import type { TxType } from "../api/types";

export interface FilterValues {
  type: TxType | "";
  symbol: string;
  from: string; // YYYY-MM-DD
  to: string; // YYYY-MM-DD
}

interface Props {
  value: FilterValues;
  onApply: (next: FilterValues) => void;
}

export const EMPTY_FILTERS: FilterValues = { type: "", symbol: "", from: "", to: "" };

export function TransactionFilters({ value, onApply }: Props) {
  const [draft, setDraft] = useState<FilterValues>(value);
  const [error, setError] = useState<string | null>(null);

  // When the URL changes (back button, Clear), show those filters.
  useEffect(() => setDraft(value), [value]);

  function update<K extends keyof FilterValues>(key: K, next: FilterValues[K]) {
    setDraft((current) => ({ ...current, [key]: next }));
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (draft.from && draft.to && draft.from > draft.to) {
      setError("'From' must be on or before 'To'.");
      return;
    }
    setError(null);
    onApply({ ...draft, symbol: draft.symbol.trim().toUpperCase() });
  }

  function clear() {
    setError(null);
    onApply(EMPTY_FILTERS);
  }

  return (
    <form className="filters" onSubmit={handleSubmit} noValidate>
      <label className="field">
        <span>Type</span>
        <select value={draft.type} onChange={(e) => update("type", e.target.value as FilterValues["type"])}>
          <option value="">All</option>
          <option value="deposit">Deposit</option>
          <option value="withdraw">Withdraw</option>
          <option value="buy">Buy</option>
          <option value="sell">Sell</option>
        </select>
      </label>
      <label className="field">
        <span>Symbol</span>
        <input
          value={draft.symbol}
          onChange={(e) => update("symbol", e.target.value)}
          placeholder="Any"
          maxLength={10}
        />
      </label>
      <label className="field">
        <span>From</span>
        <input type="date" value={draft.from} onChange={(e) => update("from", e.target.value)} />
      </label>
      <label className="field">
        <span>To</span>
        <input type="date" value={draft.to} onChange={(e) => update("to", e.target.value)} />
      </label>
      <div className="filters-actions">
        <button type="submit" className="btn btn-secondary">
          Apply
        </button>
        <button type="button" className="btn btn-ghost" onClick={clear}>
          Clear
        </button>
      </div>
      {error && (
        <p className="form-error filters-error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
