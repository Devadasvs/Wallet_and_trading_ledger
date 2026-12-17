import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { getErrorMessage } from "../api/client";
import { pricesApi, queryKeys } from "../api/endpoints";
import { formatMoney, isPositiveDecimal } from "../utils/format";

/** Prices are stored locally (no market feed), so this is how you move them. */
export function SetPriceForm({ symbols }: { symbols: string[] }) {
  const queryClient = useQueryClient();
  const [symbol, setSymbol] = useState("");
  const [price, setPrice] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: () => pricesApi.set(symbol.trim().toUpperCase(), price.trim()),
    onSuccess: () => {
      setPrice("");
      queryClient.invalidateQueries({ queryKey: queryKeys.pnl });
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!symbol.trim()) return setFormError("Enter a symbol.");
    if (!isPositiveDecimal(price)) return setFormError("Price must be a number above 0.");
    setFormError(null);
    mutation.mutate();
  }

  const error = formError ?? (mutation.isError ? getErrorMessage(mutation.error) : null);

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <div className="field-row">
        <label className="field">
          <span>Symbol</span>
          <input
            list="held-symbols"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            placeholder="AAPL"
            maxLength={10}
            autoComplete="off"
          />
          <datalist id="held-symbols">
            {symbols.map((s) => (
              <option key={s} value={s} />
            ))}
          </datalist>
        </label>
        <label className="field">
          <span>Price</span>
          <input
            inputMode="decimal"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            placeholder="190.00"
          />
        </label>
      </div>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {mutation.isSuccess && !error && (
        <p className="form-success" role="status">
          {mutation.data.symbol} is now {formatMoney(mutation.data.price)}.
        </p>
      )}

      <button type="submit" className="btn btn-secondary" disabled={mutation.isPending}>
        {mutation.isPending ? "Saving…" : "Update price"}
      </button>
    </form>
  );
}
