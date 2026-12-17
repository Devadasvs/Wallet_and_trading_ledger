import type { Transaction } from "../api/types";
import { formatDateTime, formatMoney, formatQuantity } from "../utils/format";

// Money coming in (deposit, sell) shows as +, money going out as −.
const INFLOW = new Set(["deposit", "sell"]);

export function TransactionTable({ items }: { items: Transaction[] }) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Type</th>
            <th>Symbol</th>
            <th className="num">Quantity</th>
            <th className="num">Price</th>
            <th className="num">Amount</th>
            <th className="num">Balance after</th>
          </tr>
        </thead>
        <tbody>
          {items.map((tx) => {
            const inflow = INFLOW.has(tx.type);
            return (
              <tr key={tx.id}>
                <td>{formatDateTime(tx.created_at)}</td>
                <td>
                  <span className={`badge badge-${tx.type}`}>{tx.type}</span>
                </td>
                <td>{tx.symbol ?? <span className="muted">—</span>}</td>
                <td className="num">{formatQuantity(tx.quantity)}</td>
                <td className="num">{formatMoney(tx.price)}</td>
                <td className={`num ${inflow ? "tone-profit" : "tone-loss"}`}>
                  {inflow ? "+" : "−"}
                  {formatMoney(tx.amount)}
                </td>
                <td className="num">{formatMoney(tx.balance_after)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
