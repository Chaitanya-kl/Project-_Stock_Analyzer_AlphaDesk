import Link from "next/link";
import { ArrowRight } from "lucide-react";
import type { Idea } from "@/lib/types";
import { Card } from "../ui/Card";
import { ConfidenceBadge, TierBadge } from "../ui/Badge";

export function IdeaCard({ idea }: { idea: Idea }) {
  return (
    <Link href={`/ideas/${idea.id}`}>
      <Card className="group h-full px-5 py-4 transition hover:border-[var(--accent)]">
        <div className="flex items-start justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-semibold">{idea.symbol}</span>
              <TierBadge tier={idea.tier} />
            </div>
            <p className="mt-0.5 text-xs text-[var(--text-muted)]">{idea.sector}</p>
          </div>
          <ConfidenceBadge label={idea.confidence_label} score={idea.confidence_score} />
        </div>

        <p className="mt-3 line-clamp-2 text-sm text-[var(--text-secondary)]">{idea.thesis}</p>

        <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
          <div>
            <p className="text-[var(--text-muted)]">Entry</p>
            <p className="font-medium tabular-nums">
              {idea.entry_range_low}–{idea.entry_range_high}
            </p>
          </div>
          <div>
            <p className="text-[var(--text-muted)]">Target</p>
            <p className="font-medium tabular-nums">{idea.target_1}</p>
          </div>
          <div>
            <p className="text-[var(--text-muted)]">Stop</p>
            <p className="font-medium tabular-nums">{idea.stop_loss}</p>
          </div>
        </div>

        <div className="mt-3 flex items-center justify-between text-xs text-[var(--text-muted)]">
          <span>
            RR {idea.risk_reward.toFixed(1)} · {idea.expected_holding_period}
          </span>
          <span className="flex items-center gap-1 text-[var(--accent)] opacity-0 transition group-hover:opacity-100">
            Details <ArrowRight size={12} />
          </span>
        </div>
      </Card>
    </Link>
  );
}
