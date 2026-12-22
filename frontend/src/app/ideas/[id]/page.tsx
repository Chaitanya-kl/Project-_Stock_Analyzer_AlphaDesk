"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, AlertTriangle, ShieldX, Target, TrendingDown, TrendingUp } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { Idea, OHLCVBar } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { ConfidenceBadge, TierBadge } from "@/components/ui/Badge";
import { ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { LevelsChart } from "@/components/ideas/LevelsChart";

export default function IdeaDetailPage() {
  const params = useParams<{ id: string }>();
  const ideaId = Number(params.id);

  const [idea, setIdea] = useState<Idea | null>(null);
  const [bars, setBars] = useState<OHLCVBar[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getIdea(ideaId)
      .then((i) => {
        setIdea(i);
        return api.symbolOhlcv(i.symbol);
      })
      .then((res) => setBars(res.bars))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load idea."));
  }, [ideaId]);

  if (error) return <ErrorState description={error} />;

  if (!idea) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-6 w-40" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  const agentVotes = idea.agent_votes as Record<string, Record<string, unknown>>;

  return (
    <div className="flex flex-col gap-6">
      <Link href="/ideas" className="flex w-fit items-center gap-1 text-sm text-[var(--text-muted)] hover:text-[var(--text-primary)]">
        <ArrowLeft size={14} /> Back to ideas
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold">{idea.symbol}</h1>
            <TierBadge tier={idea.tier} />
          </div>
          <p className="text-sm text-[var(--text-muted)]">
            {idea.name} · {idea.sector}
          </p>
        </div>
        <ConfidenceBadge label={idea.confidence_label} score={idea.confidence_score} />
      </div>

      <Card>
        <CardHeader title="Price &amp; Levels" subtitle="Entry / target / stop overlaid on the last 6 months" />
        <CardBody>
          <LevelsChart
            bars={bars ?? []}
            entryLow={idea.entry_range_low}
            entryHigh={idea.entry_range_high}
            target1={idea.target_1}
            target2={idea.target_2}
            stopLoss={idea.stop_loss}
          />
        </CardBody>
      </Card>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <LevelTile icon={<TrendingUp size={14} />} label="Entry" value={`${idea.entry_range_low}–${idea.entry_range_high}`} />
        <LevelTile icon={<Target size={14} />} label="Target 1" value={idea.target_1} />
        <LevelTile icon={<Target size={14} />} label="Target 2" value={idea.target_2 ?? "—"} />
        <LevelTile icon={<ShieldX size={14} />} label="Stop Loss" value={idea.stop_loss} />
        <LevelTile icon={<TrendingDown size={14} />} label="Risk:Reward" value={`1:${idea.risk_reward.toFixed(1)}`} />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Card>
          <CardHeader title="Thesis" subtitle={`Horizon: ${idea.expected_holding_period} (${idea.horizon_type})`} />
          <CardBody>
            <p className="text-sm text-[var(--text-secondary)]">{idea.thesis}</p>
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Bear Case" subtitle="Devil's Advocate Agent" />
          <CardBody>
            <p className="flex items-start gap-2 text-sm text-[var(--text-secondary)]">
              <AlertTriangle size={14} className="mt-0.5 shrink-0" style={{ color: "var(--status-serious)" }} />
              {idea.bear_case}
            </p>
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Key Catalysts" />
          <CardBody>
            {idea.key_catalysts.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)]">None flagged.</p>
            ) : (
              <ul className="list-disc space-y-1 pl-4 text-sm text-[var(--text-secondary)]">
                {idea.key_catalysts.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Key Risks" />
          <CardBody>
            {idea.key_risks.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)]">None flagged.</p>
            ) : (
              <ul className="list-disc space-y-1 pl-4 text-sm text-[var(--text-secondary)]">
                {idea.key_risks.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            )}
          </CardBody>
        </Card>
      </div>

      <Card>
        <CardHeader title="Agent Votes" subtitle="Traceability: what each agent concluded for this idea" />
        <CardBody className="overflow-x-auto">
          <table className="w-full min-w-[480px] text-sm">
            <thead>
              <tr className="border-b border-[var(--border)] text-left text-xs text-[var(--text-muted)]">
                <th className="pb-2 pr-4 font-medium">Agent</th>
                <th className="pb-2 font-medium">Output</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(agentVotes ?? {}).map(([agent, data]) => (
                <tr key={agent} className="border-b border-[var(--border)] last:border-0">
                  <td className="py-2 pr-4 font-medium capitalize">{agent.replace(/_/g, " ")}</td>
                  <td className="py-2 text-[var(--text-secondary)]">
                    {Object.entries(data)
                      .map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`)
                      .join(" · ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Invalidation" />
        <CardBody>
          <p className="text-sm text-[var(--text-secondary)]">{idea.invalidation_condition}</p>
          <p className="mt-2 text-xs text-[var(--text-muted)]">
            Data as of {new Date(idea.data_timestamp).toLocaleString()} · Idea generated {new Date(idea.created_at).toLocaleString()}
          </p>
        </CardBody>
      </Card>
    </div>
  );
}

function LevelTile({ icon, label, value }: { icon: React.ReactNode; label: string; value: string | number }) {
  return (
    <Card className="flex flex-col gap-1 px-3 py-3">
      <span className="flex items-center gap-1 text-xs text-[var(--text-muted)]">
        {icon}
        {label}
      </span>
      <span className="text-sm font-semibold tabular-nums">{value}</span>
    </Card>
  );
}
