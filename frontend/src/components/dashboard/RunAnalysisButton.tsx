"use client";

import { useRef, useState } from "react";
import { Loader2, Play } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { Button } from "../ui/Button";
import type { AnalysisRun } from "@/lib/types";

export function RunAnalysisButton({ onComplete }: { onComplete?: (run: AnalysisRun) => void }) {
  const [status, setStatus] = useState<"idle" | "running" | "error">("idle");
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = null;
  };

  const start = async () => {
    setError(null);
    setStatus("running");
    try {
      const run = await api.triggerAnalysis();
      pollRef.current = setInterval(async () => {
        try {
          const latest = await api.getRun(run.id);
          if (latest.status !== "running") {
            stopPolling();
            setStatus(latest.status === "failed" ? "error" : "idle");
            if (latest.status === "failed") setError(latest.error_message ?? "Analysis run failed.");
            onComplete?.(latest);
          }
        } catch {
          stopPolling();
          setStatus("error");
          setError("Lost connection while checking run status.");
        }
      }, 2000);
    } catch (err) {
      setStatus("error");
      setError(err instanceof ApiError ? err.message : "Failed to start analysis.");
    }
  };

  return (
    <div className="flex flex-col items-end gap-1">
      <Button onClick={start} disabled={status === "running"}>
        {status === "running" ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />}
        {status === "running" ? "Running analysis…" : "Run analysis now"}
      </Button>
      {error && <p className="max-w-xs text-right text-xs" style={{ color: "var(--status-critical)" }}>{error}</p>}
    </div>
  );
}
