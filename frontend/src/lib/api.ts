import type {
  AgentLogEntry,
  AnalysisRun,
  CircuitBreakerDecision,
  HealthResponse,
  Idea,
  LedgerEntryOut,
  LedgerStats,
  MarketOverview,
  OHLCVBar,
  Settings,
  Tier,
  WatchlistItem,
  WeeklyPnlEntry,
} from "./types";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "Could not reach the AlphaDesk backend. Is it running?");
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? detail;
    } catch {
      // ignore parse failure, fall back to statusText
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  getSettings: () => request<Settings>("/settings"),
  updateSettings: (patch: Partial<Settings>) =>
    request<Settings>("/settings", { method: "PATCH", body: JSON.stringify(patch) }),

  listIdeas: (tier?: Tier) =>
    request<Idea[]>(`/ideas${tier ? `?tier=${tier}` : ""}`),
  getIdea: (id: number) => request<Idea>(`/ideas/${id}`),

  listLedger: (tier?: Tier) =>
    request<LedgerEntryOut[]>(`/ledger${tier ? `?tier=${tier}` : ""}`),
  ledgerStats: () => request<LedgerStats[]>("/ledger/stats"),
  refreshLedger: () => request<{ updated_count: number; updated_symbols: string[] }>("/ledger/refresh", { method: "POST" }),
  weeklyPnl: (weeks = 12) => request<WeeklyPnlEntry[]>(`/ledger/weekly-pnl?weeks=${weeks}`),

  circuitBreakerStatus: () => request<CircuitBreakerDecision>("/risk/circuit-breaker"),

  triggerAnalysis: () => request<AnalysisRun>("/analysis/run", { method: "POST" }),
  listRuns: () => request<AnalysisRun[]>("/runs"),
  getRun: (id: number) => request<AnalysisRun>(`/runs/${id}`),
  getRunLog: (id: number) => request<AgentLogEntry[]>(`/runs/${id}/log`),

  marketOverview: () => request<MarketOverview>("/market/overview"),
  symbolOhlcv: (symbol: string) => request<{ symbol: string; bars: OHLCVBar[] }>(`/market/symbol/${symbol}/ohlcv`),

  portfolioReview: () => request<{ broker_connected: boolean; message: string; holdings_reviewed: number }>("/portfolio/review"),

  listWatchlist: () => request<WatchlistItem[]>("/watchlist"),
  addWatchlistItem: (symbol: string, note?: string) =>
    request<WatchlistItem>("/watchlist", { method: "POST", body: JSON.stringify({ symbol, note: note ?? "" }) }),
  removeWatchlistItem: (id: number) => request<void>(`/watchlist/${id}`, { method: "DELETE" }),
};
