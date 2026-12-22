// The ONLY place green/red should appear in this app -- reserved strictly for
// P&L / price-change semantics per the product spec, so elsewhere (confidence,
// tiers, regime) a different encoding is used and never confused with "up/down."
export function Pnl({ value, suffix = "%" }: { value: number | null | undefined; suffix?: string }) {
  if (value === null || value === undefined) {
    return <span className="text-[var(--text-muted)]">—</span>;
  }
  const color = value >= 0 ? "var(--pnl-good)" : "var(--pnl-bad)";
  const sign = value > 0 ? "+" : "";
  return (
    <span style={{ color }} className="font-medium tabular-nums">
      {sign}
      {value.toFixed(2)}
      {suffix}
    </span>
  );
}
