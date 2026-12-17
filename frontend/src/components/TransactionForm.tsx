import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { getErrorMessage } from "../api/client";
import { queryKeys, transactionsApi } from "../api/endpoints";
import type { NewTransaction, TxType } from "../api/types";
import { formatMoney, isPositiveDecimal } from "../utils/format";

const TYPE_LABELS: Record<TxType, string> = {
  deposit: "Deposit",
  withdraw: "Withdraw",
  buy: "Buy",
  sell: "Sell",
};

export function TransactionForm() {
  const queryClient = useQueryClient();
  const [type, setType] = useState<TxType>("deposit");
  const [amount, setAmount] = useState("");
  const [symbol, setSymbol] = useState("");
  const [quantity, setQuantity] = useState("");
  const [price, setPrice] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const isTrade = type === "buy" || type === "sell";
  const estimatedTotal =
    isTrade && isPositiveDecimal(quantity) && isPositiveDecimal(price)
      ? Number(quantity) * Number(price)
      : null;

  const mutation = useMutation({
    mutationFn: transactionsApi.create,
    onSuccess: (tx) => {
      // Balance, P&L and history all change after a transaction.
      queryClient.invalidateQueries({ queryKey: queryKeys.balance });
      queryClient.invalidateQueries({ queryKey: queryKeys.pnl });
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions() });

      setAmount("");
      setQuantity("");
      setPrice("");
      setSuccess(
        `${TYPE_LABELS[tx.type]} saved. New balance: ${formatMoney(tx.balance_after)}.`,
      );
    },
  });

  function validate(): NewTransaction | string {
    if (!isTrade) {
      if (!isPositiveDecimal(amount)) return "Amount must be a number above 0.";
      return { type: type as "deposit" | "withdraw", amount: amount.trim() };
    }
    if (!symbol.trim()) return "Enter a symbol, e.g. AAPL.";
    if (!isPositiveDecimal(quantity)) return "Quantity must be a number above 0.";
    if (!isPositiveDecimal(price)) return "Price must be a number above 0.";
    return {
      type: type as "buy" | "sell",
      symbol: symbol.trim().toUpperCase(),
      quantity: quantity.trim(),
      price: price.trim(),
    };
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSuccess(null);
    const result = validate();
    if (typeof result === "string") {
      setFormError(result);
      return;
    }
    setFormError(null);
    mutation.mutate(result);
  }

  function changeType(next: TxType) {
    setType(next);
    setFormError(null);
    setSuccess(null);
    mutation.reset();
  }

  const error = formError ?? (mutation.isError ? getErrorMessage(mutation.error) : null);

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <div className="segmented" role="radiogroup" aria-label="Transaction type">
        {(Object.keys(TYPE_LABELS) as TxType[]).map((t) => (
          <button
            key={t}
            type="button"
            role="radio"
            aria-checked={type === t}
            className={type === t ? "active" : undefined}
            onClick={() => changeType(t)}
          >
            {TYPE_LABELS[t]}
          </button>
        ))}
      </div>

      {isTrade ? (
        <>
          <label className="field">
            <span>Symbol</span>
            <input
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              placeholder="AAPL"
              maxLength={10}
              autoComplete="off"
            />
          </label>
          <div className="field-row">
            <label className="field">
              <span>Quantity</span>
              <input
                inputMode="decimal"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                placeholder="10"
              />
            </label>
            <label className="field">
              <span>Price</span>
              <input
                inputMode="decimal"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                placeholder="182.50"
              />
            </label>
          </div>
          {estimatedTotal !== null && (
            <p className="muted">
              {type === "buy" ? "Wallet will be debited" : "Wallet will be credited"} about{" "}
              {formatMoney(estimatedTotal)}.
            </p>
          )}
        </>
      ) : (
        <label className="field">
          <span>Amount</span>
          <input
            inputMode="decimal"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="1000.00"
          />
        </label>
      )}

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {success && !error && (
        <p className="form-success" role="status">
          {success}
        </p>
      )}

      <button type="submit" className="btn btn-primary" disabled={mutation.isPending}>
        {mutation.isPending ? "Saving…" : TYPE_LABELS[type]}
      </button>
    </form>
  );
}
