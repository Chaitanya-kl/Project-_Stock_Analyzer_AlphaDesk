"use client";

import { Area, AreaChart, ResponsiveContainer, Tooltip, YAxis } from "recharts";
import type { OHLCVBar } from "@/lib/types";
import { Pnl } from "../ui/Pnl";

const LABELS: Record<string, string> = {
  NIFTY50: "NIFTY 50",
  NIFTY_MIDCAP150: "Nifty Midcap 150",
  NIFTY_SMALLCAP250: "Nifty Smallcap 250",
  INDIA_VIX: "India VIX",
};

function MiniTooltip({ active, payload }: { active?: boolean; payload?: { payload: OHLCVBar }[] }) {
  if (!active || !payload?.length) return null;
  const bar = payload[0].payload;
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--surface-card)] px-2.5 py-1.5 text-xs shadow-md">
      <div className="text-[var(--text-muted)]">{bar.date}</div>
      <div className="font-medium tabular-nums">{bar.close.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</div>
    </div>
  );
}

export function IndexMiniChart({ name, lastClose, changePct, bars }: { name: string; lastClose: number; changePct: number; bars: OHLCVBar[] }) {
  const domainMin = Math.min(...bars.map((b) => b.close));
  const domainMax = Math.max(...bars.map((b) => b.close));

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between">
        <span className="text-sm font-medium text-[var(--text-secondary)]">{LABELS[name] ?? name}</span>
        <Pnl value={changePct} />
      </div>
      <div className="flex items-baseline gap-2">
        <span className="text-xl font-semibold tabular-nums">{lastClose.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</span>
      </div>
      <div className="h-16 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={bars} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id={`fill-${name}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--accent)" stopOpacity={0.25} />
                <stop offset="100%" stopColor="var(--accent)" stopOpacity={0} />
              </linearGradient>
            </defs>
            <YAxis domain={[domainMin, domainMax]} hide />
            <Tooltip content={<MiniTooltip />} />
            <Area type="monotone" dataKey="close" stroke="var(--accent)" strokeWidth={2} fill={`url(#fill-${name})`} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
