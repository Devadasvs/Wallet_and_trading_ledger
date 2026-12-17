import type { PositionPnL } from "../api/types";
import { formatMoney, formatPnl, formatQuantity, pnlTone } from "../utils/format";
import { EmptyState } from "./States";

export function HoldingsTable({ positions }: { positions: PositionPnL[] }) {
  if (positions.length === 0) {
    return (
      <EmptyState title="No holdings yet">
        Deposit money and buy a symbol on the Transactions page.
      </EmptyState>
    );
  }

  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th>Symbol</th>
            <th className="num">Quantity</th>
            <th className="num">Avg cost</th>
            <th className="num">Current price</th>
            <th className="num">Realized</th>
            <th className="num">Unrealized</th>
            <th className="num">Total</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((p) => {
            const closed = Number(p.quantity) === 0;
            return (
              <tr key={p.symbol} className={closed ? "row-muted" : undefined}>
                <td>
                  <strong>{p.symbol}</strong>
                  {closed && <span className="tag">Closed</span>}
                </td>
                <td className="num">{formatQuantity(p.quantity)}</td>
                <td className="num">{closed ? "—" : formatMoney(p.avg_cost)}</td>
                <td className="num">
                  {p.current_price === null ? (
                    <span className="muted">Not set</span>
                  ) : (
                    formatMoney(p.current_price)
                  )}
                </td>
                <td className={`num tone-${pnlTone(p.realized_pnl)}`}>{formatPnl(p.realized_pnl)}</td>
                <td className={`num tone-${pnlTone(p.unrealized_pnl)}`}>
                  {formatPnl(p.unrealized_pnl)}
                </td>
                <td className={`num tone-${pnlTone(p.total_pnl)}`}>
                  <strong>{formatPnl(p.total_pnl)}</strong>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
