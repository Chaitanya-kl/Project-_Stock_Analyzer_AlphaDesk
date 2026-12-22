"use client";

import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { WeeklyPnlEntry } from "@/lib/types";

function PnlTooltip({ active, payload }: { active?: boolean; payload?: { payload: WeeklyPnlEntry }[] }) {
  if (!active || !payload?.length) return null;
  const week = payload[0].payload;
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--surface-card)] px-3 py-2 text-xs shadow-md">
      <div className="text-[var(--text-muted)]">
        {week.week_start} to {week.week_end}
      </div>
      <div className="mt-1 font-medium tabular-nums" style={{ color: week.realized_pnl_rupees >= 0 ? "var(--pnl-good)" : "var(--pnl-bad)" }}>
        ₹{week.realized_pnl_rupees.toLocaleString("en-IN")}
      </div>
      <div className="text-[var(--text-muted)]">
        {week.trades_closed} trade{week.trades_closed === 1 ? "" : "s"} closed ({week.wins}W / {week.losses}L)
      </div>
      <div className="text-[var(--text-muted)]">{week.target_met ? "Target met" : "Target not met"}</div>
    </div>
  );
}

export function WeeklyPnlChart({ weeks }: { weeks: WeeklyPnlEntry[] }) {
  // Oldest -> newest, left to right, matching how a trend is normally read.
  const data = [...weeks].reverse();
  const target = weeks[0]?.target_rupees ?? 0;

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--gridline)" vertical={false} />
          <XAxis dataKey="week_start" tick={{ fontSize: 10, fill: "var(--text-muted)" }} minTickGap={20} />
          <YAxis
            tick={{ fontSize: 10, fill: "var(--text-muted)" }}
            tickFormatter={(v: number) => `₹${Math.round(v).toLocaleString("en-IN")}`}
            width={72}
          />
          <Tooltip content={<PnlTooltip />} />
          <ReferenceLine
            y={target}
            stroke="var(--accent)"
            strokeDasharray="4 4"
            label={{ value: `Target ₹${target.toLocaleString("en-IN")}`, position: "insideTopLeft", fontSize: 10, fill: "var(--accent)" }}
          />
          <ReferenceLine y={0} stroke="var(--gridline)" />
          <Bar dataKey="realized_pnl_rupees" radius={[4, 4, 4, 4]}>
            {data.map((week, i) => (
              <Cell key={i} fill={week.realized_pnl_rupees >= 0 ? "var(--pnl-good)" : "var(--pnl-bad)"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
