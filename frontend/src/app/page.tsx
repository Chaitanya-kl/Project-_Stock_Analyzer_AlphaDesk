"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Briefcase, Clock, Gauge, Shield } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { Idea, MarketOverview, Tier, WeeklyPnlEntry } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/EmptyState";
import { IndexMiniChart } from "@/components/dashboard/IndexMiniChart";
import { RunAnalysisButton } from "@/components/dashboard/RunAnalysisButton";
import { CircuitBreakerBanner } from "@/components/dashboard/CircuitBreakerBanner";
import { WeeklyPnlChart } from "@/components/dashboard/WeeklyPnlChart";
import { IdeaCard } from "@/components/ideas/IdeaCard";

const REGIME_LABEL: Record<string, string> = {
  bullish: "Bullish",
  neutral: "Neutral",
  cautious: "Cautious",
  defensive: "Defensive",
};

const TIERS: Tier[] = ["Large", "Mid", "Small"];

export default function DashboardPage() {
  const [overview, setOverview] = useState<MarketOverview | null>(null);
  const [ideas, setIdeas] = useState<Idea[] | null>(null);
  const [weeklyPnl, setWeeklyPnl] = useState<WeeklyPnlEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [overviewRes, ideasRes, weeklyRes] = await Promise.all([
        api.marketOverview(),
        api.listIdeas(),
        api.weeklyPnl(8),
      ]);
      setOverview(overviewRes);
      setIdeas(ideasRes);
      setWeeklyPnl(weeklyRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load dashboard data.");
    }
  }, []);

  useEffect(() => {
    // Intentional fetch-on-mount (and on-demand via RunAnalysisButton's onComplete);
    // `load` sets state asynchronously inside its own try/catch, not synchronously
    // in the effect body, so this doesn't cause the cascading-render pattern the
    // rule guards against.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  if (error) return <ErrorState description={error} />;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Dashboard</h1>
          <p className="text-sm text-[var(--text-muted)]">Your AI research desk for Indian equities.</p>
        </div>
        <RunAnalysisButton onComplete={load} />
      </div>

      <CircuitBreakerBanner />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="md:col-span-1">
          <CardHeader title="Market Regime" subtitle={overview?.latest_run_at ? `as of last run` : "No completed run yet"} />
          <CardBody>
            {!overview ? (
              <SkeletonCard />
            ) : overview.latest_regime ? (
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
                  <Gauge size={18} />
                </div>
                <div>
                  <p className="text-lg font-semibold">{REGIME_LABEL[overview.latest_regime] ?? overview.latest_regime}</p>
                  <p className="text-xs text-[var(--text-muted)]">Chief Strategist&apos;s latest read</p>
                </div>
              </div>
            ) : (
              <p className="text-sm text-[var(--text-muted)]">Run an analysis to get a market regime read.</p>
            )}
            {overview?.latest_exposure_ceiling_pct !== null && overview?.latest_exposure_ceiling_pct !== undefined && (
              <div className="mt-3 flex items-center gap-1.5 text-xs text-[var(--text-secondary)]">
                <Shield size={12} className="shrink-0" />
                Exposure ceiling: <span className="font-medium text-[var(--text-primary)]">{overview.latest_exposure_ceiling_pct}%</span> of normal sizing
              </div>
            )}
            {overview?.data_freshness_note && (
              <p className="mt-3 flex items-start gap-1.5 text-xs text-[var(--text-muted)]">
                <Clock size={12} className="mt-0.5 shrink-0" />
                {overview.data_freshness_note}
              </p>
            )}
          </CardBody>
        </Card>

        <Card className="md:col-span-2">
          <CardHeader title="Indexes" subtitle="Nifty 50 · Midcap 150 · Smallcap 250 · India VIX" />
          <CardBody className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {!overview
              ? Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)
              : overview.indexes.map((idx) => (
                  <IndexMiniChart key={idx.name} name={idx.name} lastClose={idx.last_close} changePct={idx.change_pct} bars={idx.bars} />
                ))}
          </CardBody>
        </Card>
      </div>

      <Card>
        <CardHeader
          title="Weekly Realized P&amp;L"
          subtitle="Actual closed-trade outcomes vs. your weekly target -- never a projection"
          action={
            <Link href="/track-record" className="text-xs font-medium text-[var(--accent)] hover:underline">
              Full track record
            </Link>
          }
        />
        <CardBody>
          {!weeklyPnl ? (
            <SkeletonCard />
          ) : weeklyPnl.every((w) => w.trades_closed === 0) ? (
            <p className="text-sm text-[var(--text-muted)]">
              No closed trades yet -- this chart fills in as ideas hit their target or stop.
            </p>
          ) : (
            <>
              <div className="mb-3 flex flex-wrap items-baseline gap-x-6 gap-y-1">
                <div>
                  <span className="text-xs text-[var(--text-muted)]">This week vs. ₹{weeklyPnl[0]?.target_rupees.toLocaleString("en-IN")} target</span>
                  <div className="text-lg font-semibold tabular-nums" style={{ color: (weeklyPnl[0]?.realized_pnl_rupees ?? 0) >= 0 ? "var(--pnl-good)" : "var(--pnl-bad)" }}>
                    {(weeklyPnl[0]?.realized_pnl_rupees ?? 0) >= 0 ? "+" : ""}
                    ₹{(weeklyPnl[0]?.realized_pnl_rupees ?? 0).toLocaleString("en-IN")}
                    <span className="ml-2 text-xs font-normal text-[var(--text-muted)]">
                      {weeklyPnl[0]?.target_met ? "target met" : "below target"}
                    </span>
                  </div>
                </div>
              </div>
              <WeeklyPnlChart weeks={weeklyPnl} />
            </>
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          title="Portfolio Snapshot"
          subtitle="Broker not connected"
          action={
            <Link href="/portfolio" className="text-xs font-medium text-[var(--accent)] hover:underline">
              View portfolio
            </Link>
          }
        />
        <CardBody>
          <div className="flex items-center gap-3 text-sm text-[var(--text-muted)]">
            <Briefcase size={16} />
            Connect a broker in Settings to see live holdings, P&amp;L, and hold/trim/exit guidance here.
          </div>
        </CardBody>
      </Card>

      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-[var(--text-secondary)]">Top Ideas</h2>
          <Link href="/ideas" className="flex items-center gap-1 text-xs font-medium text-[var(--accent)] hover:underline">
            View all ideas <ArrowRight size={12} />
          </Link>
        </div>

        {!ideas ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
        ) : ideas.length === 0 ? (
          <Card className="px-6 py-10 text-center text-sm text-[var(--text-muted)]">
            No ideas yet. Click &ldquo;Run analysis now&rdquo; above to generate the first batch.
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {TIERS.flatMap((tier) => ideas.filter((i) => i.tier === tier).slice(0, 1)).map((idea) => (
              <IdeaCard key={idea.id} idea={idea} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
