import { ReactNode } from "react";
import { Card } from "./Card";

export function StatTile({
  label,
  value,
  sub,
  valueColor,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  valueColor?: string;
}) {
  return (
    <Card className="px-5 py-4">
      <p className="text-xs font-medium uppercase tracking-wide text-[var(--text-muted)]">{label}</p>
      <p className="mt-1.5 text-2xl font-semibold tabular-nums" style={valueColor ? { color: valueColor } : undefined}>
        {value}
      </p>
      {sub && <p className="mt-1 text-xs text-[var(--text-secondary)]">{sub}</p>}
    </Card>
  );
}
