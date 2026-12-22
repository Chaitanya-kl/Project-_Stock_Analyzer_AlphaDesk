import type { ConfidenceLabel, LedgerStatus, Tier } from "@/lib/types";

function BaseBadge({ children, style, className = "" }: { children: React.ReactNode; style?: React.CSSProperties; className?: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium ${className}`}
      style={style}
    >
      {children}
    </span>
  );
}

// Tier is an identity encoding -> fixed categorical slots, never green/red (reserved for P&L).
const TIER_STYLES: Record<Tier, React.CSSProperties> = {
  Large: { background: "var(--accent-soft)", color: "var(--accent)" },
  Mid: { background: "color-mix(in srgb, var(--series-3) 18%, transparent)", color: "var(--series-3)" },
  Small: { background: "color-mix(in srgb, var(--series-4) 20%, transparent)", color: "var(--series-4)" },
};

export function TierBadge({ tier }: { tier: Tier }) {
  return <BaseBadge style={TIER_STYLES[tier]}>{tier}</BaseBadge>;
}

// Confidence deliberately avoids green/red (those are reserved for P&L); uses the
// accent + neutral ink scale instead so it never gets misread as "up/down."
const CONFIDENCE_STYLES: Record<ConfidenceLabel, React.CSSProperties> = {
  High: { background: "var(--accent-soft)", color: "var(--accent)" },
  Med: { background: "color-mix(in srgb, var(--text-secondary) 16%, transparent)", color: "var(--text-secondary)" },
  Low: { background: "color-mix(in srgb, var(--text-muted) 18%, transparent)", color: "var(--text-muted)" },
};

export function ConfidenceBadge({ label, score }: { label: ConfidenceLabel; score?: number }) {
  return (
    <BaseBadge style={CONFIDENCE_STYLES[label]}>
      {label}
      {score !== undefined && <span className="opacity-70">· {Math.round(score * 100)}</span>}
    </BaseBadge>
  );
}

const STATUS_STYLES: Record<LedgerStatus, React.CSSProperties> = {
  open: { background: "var(--accent-soft)", color: "var(--accent)" },
  target_hit: { background: "color-mix(in srgb, var(--pnl-good) 18%, transparent)", color: "var(--pnl-good)" },
  stopped_out: { background: "color-mix(in srgb, var(--pnl-bad) 18%, transparent)", color: "var(--pnl-bad)" },
  expired: { background: "color-mix(in srgb, var(--text-muted) 18%, transparent)", color: "var(--text-muted)" },
};

const STATUS_LABELS: Record<LedgerStatus, string> = {
  open: "Open",
  target_hit: "Target hit",
  stopped_out: "Stopped out",
  expired: "Expired",
};

export function LedgerStatusBadge({ status }: { status: LedgerStatus }) {
  return <BaseBadge style={STATUS_STYLES[status]}>{STATUS_LABELS[status]}</BaseBadge>;
}

export function EventRiskBadge({ level }: { level: "Low" | "Med" | "High" }) {
  const styles: Record<string, React.CSSProperties> = {
    Low: { background: "color-mix(in srgb, var(--pnl-good) 14%, transparent)", color: "var(--pnl-good)" },
    Med: { background: "color-mix(in srgb, var(--status-warning) 22%, transparent)", color: "#9a6b00" },
    High: { background: "color-mix(in srgb, var(--status-critical) 18%, transparent)", color: "var(--status-critical)" },
  };
  return <BaseBadge style={styles[level]}>{level} event risk</BaseBadge>;
}
