"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { LedgerEntryOut, LedgerStats, WeeklyPnlEntry } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Pnl } from "@/components/ui/Pnl";
import { LedgerStatusBadge } from "@/components/ui/Badge";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LineChart as LineChartIcon } from "lucide-react";
import { WeeklyPnlChart } from "@/components/dashboard/WeeklyPnlChart";

export default function TrackRecordPage() {
  const [stats, setStats] = useState<LedgerStats[] | null>(null);
  const [entries, setEntries] = useState<LedgerEntryOut[] | null>(null);
  const [weeklyPnl, setWeeklyPnl] = useState<WeeklyPnlEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [statsRes, entriesRes, weeklyRes] = await Promise.all([
        api.ledgerStats(),
        api.listLedger(),
        api.weeklyPnl(16),
      ]);
      setStats(statsRes);
      setEntries(entriesRes);
      setWeeklyPnl(weeklyRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load track record.");
    }
  }, []);

  useEffect(() => {
    // Intentional fetch-on-mount; see the same note in app/page.tsx.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  const refresh = async () => {
    setRefreshing(true);
    try {
      await api.refreshLedger();
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to refresh outcomes.");
    } finally {
      setRefreshing(false);
    }
  };

  if (error) return <ErrorState description={error} />;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Track Record</h1>
          <p className="text-sm text-[var(--text-muted)]">Every idea is logged here and auto-updated against target/stop. No survivorship bias.</p>
        </div>
        <Button variant="secondary" onClick={refresh} disabled={refreshing}>
          <RefreshCw size={16} className={refreshing ? "animate-spin" : ""} />
          Refresh outcomes
        </Button>
      </div>

      <Card>
        <CardHeader title="Weekly Realized P&amp;L vs. Target" subtitle="Last 16 weeks -- actual closed outcomes only" />
        <CardBody>
          {!weeklyPnl ? (
            <SkeletonCard />
          ) : weeklyPnl.every((w) => w.trades_closed === 0) ? (
            <p className="text-sm text-[var(--text-muted)]">No closed trades yet.</p>
          ) : (
            <>
              <WeeklyPnlChart weeks={weeklyPnl} />
              <p className="mt-2 text-xs text-[var(--text-muted)]">
                {weeklyPnl.filter((w) => w.target_met).length} of {weeklyPnl.filter((w) => w.trades_closed > 0).length} weeks
                with closed trades met the ₹{weeklyPnl[0]?.target_rupees.toLocaleString("en-IN")} target.
              </p>
            </>
          )}
        </CardBody>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {!stats
          ? Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)
          : stats.map((s) => (
              <Card key={s.tier} className="p-5">
                <h3 className="text-sm font-semibold">{s.tier} Cap</h3>
                <p className="mb-3 text-xs text-[var(--text-muted)]">
                  {s.closed_ideas} of {s.total_ideas} ideas closed
                </p>
                {s.closed_ideas === 0 ? (
                  <p className="text-sm text-[var(--text-muted)]">No closed ideas yet.</p>
                ) : (
                  <div className="grid grid-cols-2 gap-y-2 text-sm">
                    <span className="text-[var(--text-muted)]">Hit rate</span>
                    <span className="text-right font-medium tabular-nums">{s.hit_rate !== null ? `${Math.round(s.hit_rate * 100)}%` : "—"}</span>
                    <span className="text-[var(--text-muted)]">Avg win</span>
                    <span className="text-right"><Pnl value={s.avg_win_pct} /></span>
                    <span className="text-[var(--text-muted)]">Avg loss</span>
                    <span className="text-right"><Pnl value={s.avg_loss_pct} /></span>
                    <span className="text-[var(--text-muted)]">Expectancy</span>
                    <span className="text-right"><Pnl value={s.expectancy_pct} /></span>
                    <span className="text-[var(--text-muted)]">Max drawdown</span>
                    <span className="text-right"><Pnl value={s.max_drawdown_pct} /></span>
                  </div>
                )}
              </Card>
            ))}
      </div>

      <Card>
        <CardHeader title="Ledger" subtitle="Every idea ever produced, with its real outcome" />
        <CardBody className="overflow-x-auto">
          {!entries ? (
            <Skeleton2 />
          ) : entries.length === 0 ? (
            <EmptyState icon={<LineChartIcon size={28} />} title="No ledger entries yet" description="Ideas appear here automatically once an analysis run produces them." />
          ) : (
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="border-b border-[var(--border)] text-left text-xs text-[var(--text-muted)]">
                  <th className="pb-2 pr-4 font-medium">Symbol</th>
                  <th className="pb-2 pr-4 font-medium">Entry</th>
                  <th className="pb-2 pr-4 font-medium">Target</th>
                  <th className="pb-2 pr-4 font-medium">Stop</th>
                  <th className="pb-2 pr-4 font-medium">Status</th>
                  <th className="pb-2 pr-4 font-medium">Outcome</th>
                  <th className="pb-2 font-medium">Opened</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((e) => (
                  <tr key={e.id} className="border-b border-[var(--border)] last:border-0">
                    <td className="py-2 pr-4 font-medium">{e.symbol}</td>
                    <td className="py-2 pr-4 tabular-nums">{e.entry_price}</td>
                    <td className="py-2 pr-4 tabular-nums">{e.target}</td>
                    <td className="py-2 pr-4 tabular-nums">{e.stop}</td>
                    <td className="py-2 pr-4">
                      <LedgerStatusBadge status={e.status} />
                    </td>
                    <td className="py-2 pr-4">
                      <Pnl value={e.outcome_pct} />
                    </td>
                    <td className="py-2 text-[var(--text-muted)]">{new Date(e.opened_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardBody>
      </Card>
    </div>
  );
}

function Skeleton2() {
  return (
    <div className="flex flex-col gap-2">
      <div className="h-4 w-full animate-pulse rounded bg-[var(--border)]" />
      <div className="h-4 w-full animate-pulse rounded bg-[var(--border)]" />
      <div className="h-4 w-2/3 animate-pulse rounded bg-[var(--border)]" />
    </div>
  );
}
