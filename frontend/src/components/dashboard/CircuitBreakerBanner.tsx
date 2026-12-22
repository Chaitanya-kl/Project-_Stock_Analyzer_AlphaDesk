"use client";

import { useEffect, useState } from "react";
import { ShieldCheck, ShieldAlert, PauseCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { CircuitBreakerDecision } from "@/lib/types";
import { Card } from "../ui/Card";

const STATE_CONFIG = {
  allowed: {
    icon: ShieldCheck,
    label: "Trading allowed",
    color: "var(--pnl-good)",
    bg: "color-mix(in srgb, var(--pnl-good) 10%, transparent)",
  },
  cooldown: {
    icon: PauseCircle,
    label: "Cooldown active",
    color: "var(--status-warning)",
    bg: "color-mix(in srgb, var(--status-warning) 14%, transparent)",
  },
  halted: {
    icon: ShieldAlert,
    label: "Trading halted",
    color: "var(--status-critical)",
    bg: "color-mix(in srgb, var(--status-critical) 12%, transparent)",
  },
} as const;

export function CircuitBreakerBanner() {
  const [decision, setDecision] = useState<CircuitBreakerDecision | null>(null);

  useEffect(() => {
    api.circuitBreakerStatus().then(setDecision).catch(() => setDecision(null));
  }, []);

  if (!decision) return null;

  const config = STATE_CONFIG[decision.state];
  const Icon = config.icon;

  return (
    <Card className="px-5 py-4" style={{ background: config.bg }}>
      <div className="flex items-start gap-3">
        <Icon size={20} style={{ color: config.color }} className="mt-0.5 shrink-0" />
        <div className="flex-1">
          <p className="text-sm font-semibold" style={{ color: config.color }}>
            {config.label}
          </p>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{decision.reasons.join(" ")}</p>
          {decision.state !== "allowed" && decision.releases_at && (
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Releases: {new Date(decision.releases_at).toLocaleString()}
            </p>
          )}
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--text-muted)]">
            <span>Daily loss: {decision.daily_loss_pct}%</span>
            <span>Weekly loss: {decision.weekly_loss_pct}%</span>
            <span>Monthly loss: {decision.monthly_loss_pct}%</span>
            <span>Losing streak: {decision.current_losing_streak}</span>
          </div>
        </div>
      </div>
    </Card>
  );
}
