import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import { queryKeys, transactionsApi } from "../api/endpoints";
import type { TransactionQuery, TxType } from "../api/types";
import { Pagination } from "../components/Pagination";
import { EmptyState, ErrorState, Skeleton } from "../components/States";
import { TransactionFilters, type FilterValues } from "../components/TransactionFilters";
import { TransactionForm } from "../components/TransactionForm";
import { TransactionTable } from "../components/TransactionTable";

const PAGE_SIZE = 10;
const TX_TYPES = new Set(["deposit", "withdraw", "buy", "sell"]);
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** Local calendar date -> ISO instant, so "to" includes that whole day in the user's timezone. */
function startOfDay(date: string): string {
  return new Date(`${date}T00:00:00`).toISOString();
}
function endOfDay(date: string): string {
  return new Date(`${date}T23:59:59.999`).toISOString();
}

export function TransactionsPage() {
  // Filters live in the URL, so refresh, back/forward and shared links keep them.
  const [searchParams, setSearchParams] = useSearchParams();
  const paramsKey = searchParams.toString();

  const { filters, page } = useMemo(() => {
    const params = new URLSearchParams(paramsKey);
    const type = params.get("type") ?? "";
    const from = params.get("from") ?? "";
    const to = params.get("to") ?? "";
    const pageNumber = Number(params.get("page") ?? "1");
    return {
      filters: {
        type: (TX_TYPES.has(type) ? type : "") as FilterValues["type"],
        symbol: params.get("symbol") ?? "",
        from: DATE_RE.test(from) ? from : "",
        to: DATE_RE.test(to) ? to : "",
      },
      page: Number.isInteger(pageNumber) && pageNumber > 0 ? pageNumber : 1,
    };
  }, [paramsKey]);

  const query: TransactionQuery = {
    page,
    page_size: PAGE_SIZE,
    type: (filters.type || undefined) as TxType | undefined,
    symbol: filters.symbol || undefined,
    from: filters.from ? startOfDay(filters.from) : undefined,
    to: filters.to ? endOfDay(filters.to) : undefined,
  };

  const history = useQuery({
    queryKey: queryKeys.transactions(query),
    queryFn: () => transactionsApi.list(query),
    placeholderData: keepPreviousData, // keep the old page on screen while the next loads
  });

  function writeParams(next: FilterValues, nextPage: number) {
    const params = new URLSearchParams();
    if (next.type) params.set("type", next.type);
    if (next.symbol) params.set("symbol", next.symbol);
    if (next.from) params.set("from", next.from);
    if (next.to) params.set("to", next.to);
    if (nextPage > 1) params.set("page", String(nextPage));
    setSearchParams(params);
  }

  const hasFilters = Boolean(filters.type || filters.symbol || filters.from || filters.to);

  return (
    <>
      <div className="page-header">
        <h1>Transactions</h1>
      </div>

      <div className="grid-sidebar">
        <section className="card">
          <h2>New transaction</h2>
          <TransactionForm />
        </section>

        <section className="card">
          <h2>History</h2>
          <TransactionFilters value={filters} onApply={(next) => writeParams(next, 1)} />

          {history.isPending ? (
            <Skeleton lines={6} />
          ) : history.isError ? (
            <ErrorState error={history.error} onRetry={() => history.refetch()} />
          ) : history.data.total === 0 ? (
            hasFilters ? (
              <EmptyState title="No transactions match these filters">
                Try a wider date range or clear the filters.
              </EmptyState>
            ) : (
              <EmptyState title="No transactions yet">Add your first deposit with the form.</EmptyState>
            )
          ) : (
            <>
              <div className={history.isPlaceholderData ? "is-refreshing" : undefined}>
                <TransactionTable items={history.data.items} />
              </div>
              <Pagination
                page={history.data.page}
                pageSize={history.data.page_size}
                total={history.data.total}
                onChange={(next) => writeParams(filters, next)}
                disabled={history.isFetching}
              />
            </>
          )}
        </section>
      </div>
    </>
  );
}
