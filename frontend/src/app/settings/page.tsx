"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, Check, Power } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { Settings } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/EmptyState";

function Field({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-sm font-medium">{label}</span>
      {children}
      {hint && <span className="text-xs text-[var(--text-muted)]">{hint}</span>}
    </label>
  );
}

const inputClass =
  "w-full rounded-xl border border-[var(--border)] bg-[var(--surface-page)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]";

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [confirmLive, setConfirmLive] = useState(false);

  useEffect(() => {
    api.getSettings().then(setSettings).catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load settings."));
  }, []);

  const save = async (patch: Partial<Settings>) => {
    setSaving(true);
    setSaved(false);
    try {
      const updated = await api.updateSettings(patch);
      setSettings(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  if (error) return <ErrorState description={error} />;
  if (!settings) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-6 w-40" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  return (
    <div className="flex max-w-2xl flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold">Settings</h1>
        <p className="text-sm text-[var(--text-muted)]">Trading mode, risk parameters, and the kill switch.</p>
      </div>

      <Card>
        <CardHeader
          title="Trading Mode"
          subtitle="Paper is the default and recommended mode"
          action={
            <span
              className="rounded-full px-3 py-1 text-xs font-semibold"
              style={{
                background: settings.trading_mode === "paper" ? "var(--accent-soft)" : "color-mix(in srgb, var(--status-critical) 18%, transparent)",
                color: settings.trading_mode === "paper" ? "var(--accent)" : "var(--status-critical)",
              }}
            >
              {settings.trading_mode.toUpperCase()}
            </span>
          }
        />
        <CardBody className="flex flex-col gap-3">
          {settings.trading_mode === "live" && (
            <p className="flex items-start gap-2 rounded-xl bg-[color-mix(in_srgb,var(--status-critical)_10%,transparent)] p-3 text-xs" style={{ color: "var(--status-critical)" }}>
              <AlertTriangle size={14} className="mt-0.5 shrink-0" />
              Live mode is flagged, but this build has no broker connected and no live-order code path -- flipping this has no real trading effect yet.
            </p>
          )}

          {settings.trading_mode === "paper" ? (
            !confirmLive ? (
              <Button variant="secondary" onClick={() => setConfirmLive(true)} className="w-fit">
                Switch to live mode
              </Button>
            ) : (
              <div className="flex flex-col gap-2 rounded-xl border border-[var(--border)] p-3">
                <p className="text-sm">Are you sure? Live mode is meant for real order placement once a broker is connected.</p>
                <div className="flex gap-2">
                  <Button
                    variant="danger"
                    onClick={() => {
                      save({ trading_mode: "live" });
                      setConfirmLive(false);
                    }}
                  >
                    Confirm switch to live
                  </Button>
                  <Button variant="ghost" onClick={() => setConfirmLive(false)}>
                    Cancel
                  </Button>
                </div>
              </div>
            )
          ) : (
            <Button variant="secondary" onClick={() => save({ trading_mode: "paper" })} className="w-fit">
              Switch back to paper mode
            </Button>
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Kill Switch" subtitle="Instantly blocks all order placement (paper and live)" />
        <CardBody>
          <Button
            variant={settings.kill_switch_enabled ? "danger" : "secondary"}
            onClick={() => save({ kill_switch_enabled: !settings.kill_switch_enabled })}
          >
            <Power size={16} />
            {settings.kill_switch_enabled ? "Kill switch ON -- click to disable" : "Kill switch OFF -- click to enable"}
          </Button>
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Risk Parameters" />
        <CardBody className="flex flex-col gap-4">
          <Field label="Paper capital (₹)" hint="Used to size positions in generated ideas">
            <input
              type="number"
              defaultValue={settings.paper_capital}
              className={inputClass}
              onBlur={(e) => save({ paper_capital: Number(e.target.value) })}
            />
          </Field>
          <Field label="Max risk per trade (%)" hint="Hard ceiling -- Kelly sizing below can only shrink this, never raise it">
            <input
              type="number"
              step="0.1"
              defaultValue={settings.max_risk_per_trade_pct}
              className={inputClass}
              onBlur={(e) => save({ max_risk_per_trade_pct: Number(e.target.value) })}
            />
          </Field>
          <Field label="Max order value (₹)" hint="Hard cap per order once live trading is connected">
            <input
              type="number"
              defaultValue={settings.max_order_value}
              className={inputClass}
              onBlur={(e) => save({ max_order_value: Number(e.target.value) })}
            />
          </Field>
          <Field label="Max orders per day" hint="Hard cap once live trading is connected">
            <input
              type="number"
              defaultValue={settings.max_orders_per_day}
              className={inputClass}
              onBlur={(e) => save({ max_orders_per_day: Number(e.target.value) })}
            />
          </Field>
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          title="Kelly-Informed Sizing"
          subtitle="Scales position size off this tier's ACTUAL win rate and avg win/loss once enough trades have closed"
        />
        <CardBody className="flex flex-col gap-4">
          <Button
            variant={settings.use_kelly_sizing ? "secondary" : "ghost"}
            onClick={() => save({ use_kelly_sizing: !settings.use_kelly_sizing })}
            className="w-fit"
          >
            {settings.use_kelly_sizing ? "Enabled -- click to disable" : "Disabled -- click to enable"}
          </Button>
          <Field label="Minimum closed trades before trusting Kelly" hint="Below this sample size, the fixed-fractional cap above is used instead">
            <input
              type="number"
              defaultValue={settings.kelly_min_sample_size}
              className={inputClass}
              onBlur={(e) => save({ kelly_min_sample_size: Number(e.target.value) })}
            />
          </Field>
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          title="Drawdown Circuit Breaker"
          subtitle="Halts new idea generation after real, realized losses -- the main mechanism for surviving a bad stretch"
        />
        <CardBody className="flex flex-col gap-4">
          <Field label="Max daily loss (%)" hint="Trading halts for the rest of the IST day once realized losses reach this">
            <input
              type="number"
              step="0.1"
              defaultValue={settings.max_daily_loss_pct}
              className={inputClass}
              onBlur={(e) => save({ max_daily_loss_pct: Number(e.target.value) })}
            />
          </Field>
          <Field label="Max weekly loss (%)" hint="Trading halts until next Monday once realized losses reach this">
            <input
              type="number"
              step="0.1"
              defaultValue={settings.max_weekly_loss_pct}
              className={inputClass}
              onBlur={(e) => save({ max_weekly_loss_pct: Number(e.target.value) })}
            />
          </Field>
          <Field label="Max monthly loss (%)" hint="Trading halts until next month once realized losses reach this">
            <input
              type="number"
              step="0.1"
              defaultValue={settings.max_monthly_loss_pct}
              className={inputClass}
              onBlur={(e) => save({ max_monthly_loss_pct: Number(e.target.value) })}
            />
          </Field>
          <Field label="Losing-streak cooldown trigger" hint="Consecutive realized losses that trigger a cooldown">
            <input
              type="number"
              defaultValue={settings.losing_streak_halt_n}
              className={inputClass}
              onBlur={(e) => save({ losing_streak_halt_n: Number(e.target.value) })}
            />
          </Field>
          <Field label="Cooldown duration (hours)">
            <input
              type="number"
              defaultValue={settings.losing_streak_cooldown_hours}
              className={inputClass}
              onBlur={(e) => save({ losing_streak_cooldown_hours: Number(e.target.value) })}
            />
          </Field>
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          title="Weekly Income Target"
          subtitle="A reporting target only -- it is never fed into sizing or idea generation, so the system can never 'try harder' to hit it by taking more risk"
        />
        <CardBody>
          <Field label="Target (₹ per week)" hint="Shown on the Dashboard and Track Record against your actual realized P&L">
            <input
              type="number"
              defaultValue={settings.weekly_income_target_rupees}
              className={inputClass}
              onBlur={(e) => save({ weekly_income_target_rupees: Number(e.target.value) })}
            />
          </Field>
        </CardBody>
      </Card>

      <div className="flex items-center gap-2 text-sm text-[var(--text-muted)]">
        {saving && "Saving…"}
        {saved && (
          <span className="flex items-center gap-1" style={{ color: "var(--pnl-good)" }}>
            <Check size={14} /> Saved
          </span>
        )}
      </div>
    </div>
  );
}
