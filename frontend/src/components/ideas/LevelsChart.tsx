"use client";

import { CartesianGrid, Line, ComposedChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { OHLCVBar } from "@/lib/types";

function LevelsTooltip({ active, payload }: { active?: boolean; payload?: { payload: OHLCVBar }[] }) {
  if (!active || !payload?.length) return null;
  const bar = payload[0].payload;
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--surface-card)] px-2.5 py-1.5 text-xs shadow-md">
      <div className="text-[var(--text-muted)]">{bar.date}</div>
      <div className="font-medium tabular-nums">{bar.close.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</div>
    </div>
  );
}

export function LevelsChart({
  bars,
  entryLow,
  entryHigh,
  target1,
  target2,
  stopLoss,
}: {
  bars: OHLCVBar[];
  entryLow: number;
  entryHigh: number;
  target1: number;
  target2: number | null;
  stopLoss: number;
}) {
  if (bars.length === 0) {
    return <p className="py-10 text-center text-sm text-[var(--text-muted)]">Price history unavailable for this symbol right now.</p>;
  }

  const values = [...bars.map((b) => b.close), entryLow, entryHigh, target1, target2 ?? target1, stopLoss];
  const domainMin = Math.min(...values) * 0.97;
  const domainMax = Math.max(...values) * 1.03;

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={bars} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--gridline)" vertical={false} />
          <XAxis dataKey="date" tick={{ fontSize: 10, fill: "var(--text-muted)" }} minTickGap={40} />
          <YAxis
            domain={[domainMin, domainMax]}
            tick={{ fontSize: 10, fill: "var(--text-muted)" }}
            tickFormatter={(value: number) => Math.round(value).toLocaleString("en-IN")}
            width={64}
          />
          <Tooltip content={<LevelsTooltip />} />

          <ReferenceLine y={entryHigh} stroke="var(--accent)" strokeDasharray="4 4" label={{ value: "Entry", position: "insideTopLeft", fontSize: 10, fill: "var(--accent)" }} />
          <ReferenceLine y={entryLow} stroke="var(--accent)" strokeDasharray="4 4" />
          <ReferenceLine y={target1} stroke="var(--pnl-good)" strokeDasharray="4 4" label={{ value: "Target 1", position: "insideTopLeft", fontSize: 10, fill: "var(--pnl-good)" }} />
          {target2 && (
            <ReferenceLine y={target2} stroke="var(--pnl-good)" strokeDasharray="2 6" strokeOpacity={0.6} label={{ value: "Target 2", position: "insideTopLeft", fontSize: 10, fill: "var(--pnl-good)" }} />
          )}
          <ReferenceLine y={stopLoss} stroke="var(--pnl-bad)" strokeDasharray="4 4" label={{ value: "Stop", position: "insideBottomLeft", fontSize: 10, fill: "var(--pnl-bad)" }} />

          <Line type="monotone" dataKey="close" stroke="var(--text-primary)" strokeWidth={2} dot={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
