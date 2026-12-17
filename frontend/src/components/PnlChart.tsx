import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { PositionPnL } from "../api/types";
import { formatAxisMoney, formatPnl } from "../utils/format";
import { EmptyState } from "./States";

const PROFIT = "#15803d";
const LOSS = "#dc2626";

/**
 * Total P&L (realized + unrealized) per symbol.
 *
 * Chosen over "balance over time" because the balance only tracks cash:
 * buying shares lowers it even though nothing was lost, which would read as
 * a loss on a chart. P&L per symbol answers "what is making or losing money?".
 */
export function PnlChart({ positions }: { positions: PositionPnL[] }) {
  const data = positions.map((p) => ({ symbol: p.symbol, pnl: Number(p.total_pnl) }));

  if (data.length === 0) {
    return <EmptyState title="Nothing to chart yet">Your P&L per symbol appears after your first trade.</EmptyState>;
  }

  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="symbol" tickLine={false} />
          <YAxis tickLine={false} axisLine={false} width={72} tickFormatter={(v: number) => formatAxisMoney(v)} />
          <Tooltip
            formatter={(value) => [formatPnl(Number(value)), "Total P&L"]}
            cursor={{ fill: "rgba(0,0,0,0.04)" }}
          />
          <ReferenceLine y={0} stroke="#9ca3af" />
          <Bar dataKey="pnl" radius={[4, 4, 0, 0]} maxBarSize={56}>
            {data.map((d) => (
              <Cell key={d.symbol} fill={d.pnl >= 0 ? PROFIT : LOSS} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
