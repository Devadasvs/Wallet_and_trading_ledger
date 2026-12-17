import { useQuery } from "@tanstack/react-query";

import { pnlApi, queryKeys, walletApi } from "../api/endpoints";
import { HoldingsTable } from "../components/HoldingsTable";
import { PnlChart } from "../components/PnlChart";
import { SetPriceForm } from "../components/SetPriceForm";
import { StatCard } from "../components/StatCard";
import { ErrorState, Skeleton } from "../components/States";
import { formatMoney, formatPnl, pnlTone } from "../utils/format";

export function DashboardPage() {
  const balance = useQuery({ queryKey: queryKeys.balance, queryFn: walletApi.balance });
  const pnl = useQuery({ queryKey: queryKeys.pnl, queryFn: pnlApi.get });

  return (
    <>
      <div className="page-header">
        <h1>Dashboard</h1>
        {pnl.data && <span className="muted">P&amp;L method: average cost</span>}
      </div>

      <section className="stats">
        {balance.isPending ? (
          <div className="card stat">
            <Skeleton lines={2} />
          </div>
        ) : balance.isError ? (
          <div className="card stat">
            <ErrorState error={balance.error} onRetry={() => balance.refetch()} />
          </div>
        ) : (
          <StatCard label="Wallet balance" value={formatMoney(balance.data.balance)} />
        )}

        {pnl.isPending &&
          [1, 2, 3].map((i) => (
            <div key={i} className="card stat">
              <Skeleton lines={2} />
            </div>
          ))}

        {pnl.data && (
          <>
            <StatCard
              label="Realized P&L"
              value={formatPnl(pnl.data.realized_pnl)}
              tone={pnlTone(pnl.data.realized_pnl)}
              hint="Locked in by sells"
            />
            <StatCard
              label="Unrealized P&L"
              value={formatPnl(pnl.data.unrealized_pnl)}
              tone={pnlTone(pnl.data.unrealized_pnl)}
              hint="On holdings, at current prices"
            />
            <StatCard
              label="Total P&L"
              value={formatPnl(pnl.data.total_pnl)}
              tone={pnlTone(pnl.data.total_pnl)}
            />
          </>
        )}
      </section>

      {pnl.isError ? (
        <div className="card">
          <ErrorState error={pnl.error} onRetry={() => pnl.refetch()} />
        </div>
      ) : (
        <>
          <section className="grid-2">
            <div className="card">
              <h2>P&amp;L per symbol</h2>
              {pnl.isPending ? <Skeleton lines={6} /> : <PnlChart positions={pnl.data.positions} />}
            </div>
            <div className="card">
              <h2>Update a market price</h2>
              <p className="muted">
                Prices are stored locally, not fetched from a market. Changing one updates unrealized P&amp;L.
              </p>
              <SetPriceForm symbols={pnl.data?.positions.map((p) => p.symbol) ?? []} />
            </div>
          </section>

          <section className="card">
            <h2>Holdings</h2>
            {pnl.isPending ? <Skeleton lines={4} /> : <HoldingsTable positions={pnl.data.positions} />}
          </section>
        </>
      )}
    </>
  );
}
