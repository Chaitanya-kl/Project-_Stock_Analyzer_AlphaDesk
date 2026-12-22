"use client";

import { useEffect, useState } from "react";
import { ScrollText, AlertCircle } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { AgentLogEntry, AnalysisRun } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";

const STATUS_COLOR: Record<string, string> = {
  running: "var(--accent)",
  completed: "var(--pnl-good)",
  failed: "var(--status-critical)",
};

export default function AgentLogPage() {
  const [runs, setRuns] = useState<AnalysisRun[] | null>(null);
  const [selectedRun, setSelectedRun] = useState<number | null>(null);
  const [log, setLog] = useState<AgentLogEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listRuns()
      .then((r) => {
        setRuns(r);
        if (r.length > 0) setSelectedRun(r[0].id);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load runs."));
  }, []);

  useEffect(() => {
    if (selectedRun === null) return;
    // Reset to a loading state when the selected run changes, then fetch its log --
    // the synchronous reset is intentional, not a cascading-render bug.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLog(null);
    api.getRunLog(selectedRun).then(setLog).catch(() => setLog([]));
  }, [selectedRun]);

  if (error) return <ErrorState description={error} />;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold">Agent Log</h1>
        <p className="text-sm text-[var(--text-muted)]">Full transparent reasoning trail -- which agent said what, and when.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[260px_1fr]">
        <Card className="h-fit">
          <CardHeader title="Runs" />
          <CardBody className="flex flex-col gap-1 p-0 px-2 pb-2">
            {!runs ? (
              <Skeleton className="m-3 h-20" />
            ) : runs.length === 0 ? (
              <p className="px-3 py-2 text-sm text-[var(--text-muted)]">No runs yet.</p>
            ) : (
              runs.map((run) => (
                <button
                  key={run.id}
                  onClick={() => setSelectedRun(run.id)}
                  className={`flex flex-col gap-0.5 rounded-xl px-3 py-2 text-left text-sm transition ${
                    selectedRun === run.id ? "bg-[var(--accent-soft)]" : "hover:bg-[var(--border)]"
                  }`}
                >
                  <span className="flex items-center gap-2 font-medium">
                    Run #{run.id}
                    <span className="h-1.5 w-1.5 rounded-full" style={{ background: STATUS_COLOR[run.status] }} />
                  </span>
                  <span className="text-xs text-[var(--text-muted)]">{new Date(run.started_at).toLocaleString()}</span>
                  {run.regime && <span className="text-xs capitalize text-[var(--text-secondary)]">{run.regime}</span>}
                </button>
              ))
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title={selectedRun ? `Run #${selectedRun} Log` : "Log"} />
          <CardBody>
            {!runs || runs.length === 0 ? (
              <EmptyState icon={<ScrollText size={28} />} title="No agent activity yet" description="Run an analysis from the Dashboard to see the reasoning trail here." />
            ) : log === null ? (
              <Skeleton className="h-40" />
            ) : log.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)]">No log entries for this run.</p>
            ) : (
              <ol className="flex flex-col gap-3 border-l border-[var(--border)] pl-4">
                {log.map((entry) => (
                  <li key={entry.id} className="relative">
                    <span className="absolute -left-[21px] top-1.5 h-2 w-2 rounded-full bg-[var(--accent)]" />
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="text-sm font-semibold">{entry.agent_name}</span>
                      {entry.symbol && (
                        <span className="rounded-full bg-[var(--border)] px-2 py-0.5 text-xs font-medium">{entry.symbol}</span>
                      )}
                      <span className="text-xs text-[var(--text-muted)]">{new Date(entry.created_at).toLocaleTimeString()}</span>
                    </div>
                    <p className="mt-0.5 text-sm text-[var(--text-secondary)]">{entry.message}</p>
                  </li>
                ))}
              </ol>
            )}

            {runs?.find((r) => r.id === selectedRun)?.status === "failed" && (
              <p className="mt-4 flex items-start gap-2 rounded-xl bg-[color-mix(in_srgb,var(--status-critical)_10%,transparent)] p-3 text-sm" style={{ color: "var(--status-critical)" }}>
                <AlertCircle size={14} className="mt-0.5 shrink-0" />
                {runs.find((r) => r.id === selectedRun)?.error_message}
              </p>
            )}
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
