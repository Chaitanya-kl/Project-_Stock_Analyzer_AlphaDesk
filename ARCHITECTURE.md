# AlphaDesk — Architecture

## What this is
AlphaDesk is a local-first, multi-agent research and portfolio cockpit for Indian
equities (NSE). Nine specialised agents, coordinated by a "Chief Strategist"
orchestrator, produce tiered stock ideas (Large/Mid/Small cap) with entry/target/stop,
holding period, confidence, thesis, and risks. Every idea is traceable to the agents
and data behind it and is tracked to a real outcome in a Track Record Ledger.
Paper-trading is the only mode that exists right now; broker/live-order integration is
a deliberately deferred follow-up.

## Non-negotiable principles
- No guaranteed-return claims; every idea carries a bear case, stop-loss, and
  calibrated confidence.
- Full traceability: which agent said what, from which data, as of when (Agent Log).
- Every idea is logged to the ledger and outcomes are tracked automatically.
- Paper-trading by default; nothing in this codebase can place a live order.
- No secrets in code or git; `.env` only, never logged.
- Missing/stale/conflicting data lowers confidence rather than being guessed away.

## Component overview

```
                        ┌───────────────────────────┐
                        │   Chief Strategist           │
                        │   (Orchestrator)             │
                        └────────────┬──────────────────┘
     ┌───────────┬───────────┬───────┴────────┬──────────────┬────────────────┐
     ▼           ▼           ▼                ▼              ▼                ▼
 Market      Universe/   Fundamental      Technical     Events &        Risk Manager
 Regime      Screening    Analyst          Analyst       Sentiment      (deterministic:
 (LLM)      (deterministic (LLM)           (LLM, uses     (LLM, no live   position size,
             quant rank)                   computed       announcements   R:R >= 1:2 gate)
                                            indicators)    feed -- says so)
     │           │           │                │              │                │
     └───────────┴─────┬─────┴────────────────┴──────────────┴────────────────┘
                        ▼
              Devil's Advocate Agent (LLM, bear-case stress test)
                        │
                        ▼
              Final Idea (Pydantic schema) ──► Ideas table ──► Ledger table
                        ▲                                              │
                        │                                     Reviewer/Ledger Agent
              Portfolio Agent (dormant;                        (deterministic stats:
               "no broker connected" until                      hit rate, expectancy,
               Phase 8 is built)                                 max drawdown)

     LLM layer: OpenRouterProvider (+ Anthropic/Gemini/OpenAI interface stubs),
                selected via LLM_PROVIDER / OPENROUTER_MODEL env vars
     Data layer: NSE archive (universe list) + Yahoo Finance (OHLCV, fundamentals,
                 indexes), disk-cached, with graceful fallback + staleness flags

     FastAPI backend (app/) ⇄ Next.js frontend (frontend/): Dashboard, Ideas,
     Idea Detail, Portfolio, Track Record, Watchlist, Settings, Agent Log
```

### Why some agents are LLM calls and some aren't
Market Regime, Fundamental, Technical (narrative layer), Events & Sentiment, and
Devil's Advocate require judgment on ambiguous/qualitative input -- that's what an LLM
is for. Universe & Screening (ranking ~500 stocks by computed momentum), Risk Manager
(position-size arithmetic and the 1:2 R:R gate), and Reviewer/Ledger (hit
rate/expectancy/drawdown arithmetic) are pure computation with real-money-adjacent
correctness requirements -- an LLM call there would be slower, costlier, and strictly
riskier for zero benefit. All of them still log to the Agent Log for traceability.

## Data layer (`app/data/`)
- **`universe.py`**: NIFTY 500 constituent list from `archives.nseindia.com` (the
  static archive is reachable even though the main nseindia.com site actively blocks
  non-browser traffic). Falls back to a bundled CSV snapshot if the live fetch fails,
  and flags the result as stale when it does.
- **`price_provider.py`**: OHLCV history, index snapshots, market cap, and
  fundamentals via Yahoo Finance (`<SYMBOL>.NS`). Batch-downloads OHLCV, parallelizes
  market-cap lookups, and disk-caches everything aggressively (`app/data/cache.py`)
  since Yahoo rate-limits under heavy unthrottled use.
- **`provider.py`** (`MarketDataService`): ranks the universe by market cap into
  Large (top 100) / Mid (101-250) / Small (251+) -- a proxy for the official
  SEBI/AMFI classification, not the real thing -- and applies per-tier liquidity
  floors (avg 20-day traded value), strictest for Small per spec.

## Screening engine (`app/screening/`)
Pure Python, fully unit-tested, no I/O: SMA/EMA/RSI/MACD, 52-week range, relative
strength vs. index, ATR-based entry/stop/target proposals (`propose_entry_and_stop`,
`propose_targets` -- targets are risk-multiples off the real stop distance and the
stock's own 52-week high, never a flat percentage), and a composite `momentum_score`
used to shortlist candidates before any LLM call happens.

## Agents (`app/agents/`)
Each LLM-backed agent (`base.py: LLMAgent`) takes a Pydantic output schema
(`schemas.py`) and calls `LLMProvider.generate_structured()` -- the provider is
swappable without touching agent code. Prompts are built to pass only
pre-computed, correct numbers (never asking the model to invent a price level or a
specific event date) and to explicitly admit data gaps rather than guess.

## Orchestrator (`app/orchestrator.py`)
`ChiefStrategist.run_full_analysis()`: regime → universe snapshot + liquidity filter →
quant screening per tier → per-candidate fundamental/technical/events analysis → risk
gate (drops ideas below 1:2 R:R) → Devil's Advocate (drops/downgrades ideas with an
unanswered bear case) → persists the survivors as `Idea` + `LedgerEntry` rows, logging
every step to `AgentLogEntry` under an `AnalysisRun`. A failed run is recorded with its
error, never silently lost.

## Ledger (`app/ledger_outcomes.py`)
`update_ledger_outcomes()` compares each open ledger entry's current price to its
target/stop (and a fixed per-horizon-type expiry window) and closes it out with a real
`outcome_pct`. This is what makes the Track Record page honest rather than
write-only.

## Backend API (`app/api/routes/`)
`/health`, `/settings`, `/ideas`, `/ledger` (+ `/ledger/stats`, `/ledger/refresh`),
`/analysis/run` (background task, poll `/runs/{id}`), `/runs/{id}/log`,
`/market/overview`, `/market/symbol/{symbol}/ohlcv`, `/portfolio/review`,
`/watchlist`. CORS is open to `http://localhost:3000`.

## Scheduler (`app/scheduler.py`)
APScheduler, `Asia/Kolkata` timezone: pre-market (9:00 AM, regime + screening via a
full run) and post-market (3:45 PM, ledger refresh + full run) on weekdays. No NSE
holiday calendar yet -- documented limitation, not a blocker.

## Frontend (`frontend/`)
Next.js 16 (App Router) + TypeScript + Tailwind v4, dark-mode default with a light
toggle, Recharts for the index mini-charts and the idea-detail levels chart. Color
semantics follow the spec strictly: green/red are reserved for literal P&L (the `Pnl`
component) and never reused for confidence, tier, or regime badges, which get their
own non-R/G encodings instead.

## Security posture
- All secrets live in `backend/.env` (gitignored), never logged (`Settings.__repr__`
  is overridden), never sent to the LLM.
- SQLite file is gitignored.
- Trading mode and kill switch live in the `Setting` DB row, not an env var, so
  disabling trading never requires a redeploy -- though right now there is no
  live-order code path at all, so there is nothing for the kill switch to actually
  stop yet.

## Deferred (not built)
- Broker/MCP connector, live order placement, encrypted token storage (Phase 8).
- Screener.in-based fundamentals (explicitly skipped in favor of a no-login source).
- A real corporate-announcements/earnings-calendar feed for the Events & Sentiment
  Agent (it says so rather than inventing dates).
- Historical backtest of the screening logic (Phase 5's backtest component).
- NSE trading-holiday calendar for the scheduler.
- Git repository (by request).
