export type Tier = "Large" | "Mid" | "Small";
export type HorizonType = "swing" | "positional" | "long-term";
export type ConfidenceLabel = "Low" | "Med" | "High";
export type LedgerStatus = "open" | "target_hit" | "stopped_out" | "expired";
export type RunStatus = "running" | "completed" | "failed";
export type TradingMode = "paper" | "live";
export type CircuitBreakerState = "allowed" | "cooldown" | "halted";

export interface OHLCVBar {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface Idea {
  id: number;
  run_id: number | null;
  symbol: string;
  name: string;
  tier: Tier;
  sector: string;
  thesis: string;
  entry_range_low: number;
  entry_range_high: number;
  target_1: number;
  target_2: number | null;
  stop_loss: number;
  expected_holding_period: string;
  horizon_type: HorizonType;
  risk_reward: number;
  confidence_label: ConfidenceLabel;
  confidence_score: number;
  key_catalysts: string[];
  key_risks: string[];
  bear_case: string;
  invalidation_condition: string;
  data_timestamp: string;
  agent_votes: Record<string, unknown>;
  created_at: string;
}

export interface LedgerEntryOut {
  id: number;
  idea_id: number;
  symbol: string;
  entry_price: number;
  target: number;
  stop: number;
  quantity: number;
  horizon: string;
  status: LedgerStatus;
  outcome_pct: number | null;
  opened_at: string;
  closed_at: string | null;
}

export interface WeeklyPnlEntry {
  week_start: string;
  week_end: string;
  realized_pnl_rupees: number;
  trades_closed: number;
  wins: number;
  losses: number;
  target_rupees: number;
  target_met: boolean;
}

export interface CircuitBreakerDecision {
  state: CircuitBreakerState;
  trading_allowed: boolean;
  reasons: string[];
  daily_loss_pct: number;
  weekly_loss_pct: number;
  monthly_loss_pct: number;
  current_losing_streak: number;
  releases_at: string | null;
}

export interface LedgerStats {
  tier: string;
  total_ideas: number;
  closed_ideas: number;
  hit_rate: number | null;
  avg_win_pct: number | null;
  avg_loss_pct: number | null;
  expectancy_pct: number | null;
  max_drawdown_pct: number | null;
}

export interface AnalysisRun {
  id: number;
  status: RunStatus;
  regime: string | null;
  exposure_ceiling_pct: number | null;
  circuit_breaker_state: string | null;
  data_is_stale: boolean;
  data_freshness_note: string;
  started_at: string;
  finished_at: string | null;
  error_message: string | null;
}

export interface AgentLogEntry {
  id: number;
  agent_name: string;
  symbol: string | null;
  message: string;
  created_at: string;
}

export interface IndexOut {
  name: string;
  last_close: number;
  change_pct: number;
  bars: OHLCVBar[];
  as_of: string;
}

export interface MarketOverview {
  indexes: IndexOut[];
  latest_regime: string | null;
  latest_exposure_ceiling_pct: number | null;
  latest_run_at: string | null;
  data_is_stale: boolean | null;
  data_freshness_note: string | null;
}

export interface Settings {
  trading_mode: TradingMode;
  kill_switch_enabled: boolean;
  max_risk_per_trade_pct: number;
  max_order_value: number;
  max_orders_per_day: number;
  paper_capital: number;
  max_daily_loss_pct: number;
  max_weekly_loss_pct: number;
  max_monthly_loss_pct: number;
  losing_streak_halt_n: number;
  losing_streak_cooldown_hours: number;
  use_kelly_sizing: boolean;
  kelly_min_sample_size: number;
  weekly_income_target_rupees: number;
}

export interface WatchlistItem {
  id: number;
  symbol: string;
  note: string;
  created_at: string;
}

export interface HealthResponse {
  status: string;
  trading_mode: TradingMode;
  kill_switch_enabled: boolean;
  disclaimer: string;
}
