"use client";

import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { Idea, Tier } from "@/lib/types";
import { Tabs } from "@/components/ui/Tabs";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { IdeaCard } from "@/components/ideas/IdeaCard";
import { Lightbulb } from "lucide-react";

export default function IdeasPage() {
  const [tier, setTier] = useState<Tier>("Large");
  const [ideas, setIdeas] = useState<Idea[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Reset to a loading state when the tier tab changes, then fetch that tier's
    // ideas -- the synchronous resets are intentional, not a cascading-render bug.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setIdeas(null);
    setError(null);
    api
      .listIdeas(tier)
      .then(setIdeas)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load ideas."));
  }, [tier]);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Ideas</h1>
          <p className="text-sm text-[var(--text-muted)]">Ranked by confidence from the latest analysis run.</p>
        </div>
        <Tabs
          tabs={[
            { value: "Large", label: "Large Cap" },
            { value: "Mid", label: "Mid Cap" },
            { value: "Small", label: "Small Cap" },
          ]}
          active={tier}
          onChange={setTier}
        />
      </div>

      {error ? (
        <ErrorState description={error} />
      ) : !ideas ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : ideas.length === 0 ? (
        <EmptyState
          icon={<Lightbulb size={28} />}
          title={`No ${tier.toLowerCase()}-cap ideas yet`}
          description="Run an analysis from the Dashboard to generate ideas for this tier."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {ideas.map((idea) => (
            <IdeaCard key={idea.id} idea={idea} />
          ))}
        </div>
      )}
    </div>
  );
}
