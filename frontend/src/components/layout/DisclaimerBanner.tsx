"use client";

import { useEffect, useState } from "react";
import { ShieldAlert, ChevronDown, ChevronUp, WifiOff } from "lucide-react";
import { api } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";

export function DisclaimerBanner() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [unreachable, setUnreachable] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setUnreachable(true));
  }, []);

  if (unreachable) {
    return (
      <div className="flex items-center gap-2 border-b border-[var(--border)] bg-[color-mix(in_srgb,var(--status-critical)_12%,transparent)] px-4 py-2 text-xs text-[var(--status-critical)]">
        <WifiOff size={14} />
        Backend not reachable at the configured API URL. Start it with{" "}
        <code className="rounded bg-black/10 px-1">uvicorn app.main:app --reload</code>.
      </div>
    );
  }

  if (!health) return <div className="h-9 border-b border-[var(--border)]" />;

  return (
    <div className="border-b border-[var(--border)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] px-4 py-2 text-xs text-[var(--text-secondary)]">
      <button onClick={() => setExpanded((e) => !e)} className="flex w-full items-center gap-2 text-left">
        <ShieldAlert size={14} className="shrink-0 text-[var(--accent)]" />
        <span className="flex-1 truncate">
          Decision-support, not investment advice.{" "}
          <span className="font-medium text-[var(--text-primary)]">
            Mode: {health.trading_mode.toUpperCase()}
            {health.kill_switch_enabled ? " · KILL SWITCH ON" : ""}
          </span>
        </span>
        {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
      </button>
      {expanded && <p className="mt-2 max-w-3xl">{health.disclaimer}</p>}
    </div>
  );
}
