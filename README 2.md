# AlphaDesk

Local-first multi-agent research & portfolio cockpit for Indian equities. See
`ARCHITECTURE.md` for the system design. Phases 1–7 of the original build plan are
done: real data, screening, all 9 agents, the orchestrator, the full REST API, and a
Next.js dashboard. Broker/MCP integration (Phase 8) is intentionally deferred.

## 1. Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` and set your LLM key -- nothing generates real ideas without one.
Pick ONE provider:

```
# Option A: OpenRouter (proxies Claude/GPT/Gemini/Llama/... through one key)
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-...        # from https://openrouter.ai/keys
OPENROUTER_MODEL=anthropic/claude-sonnet-4.5   # any OpenRouter model slug works

# Option B: NVIDIA build.nvidia.com (mostly open-weight models, billed on your NVIDIA account)
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=nvapi-...            # from https://build.nvidia.com
NVIDIA_MODEL=nvidia/nemotron-3-ultra-550b-a55b   # any build.nvidia.com model id works
```

(`anthropic`, `gemini`, and `openai` are also wired up if you'd rather use one of
those APIs directly.)

Run it:

```bash
uvicorn app.main:app --reload
# API at http://localhost:8000, docs at http://localhost:8000/docs
```

Test it:

```bash
pytest   # 137 tests, no network required
```

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
# Dashboard at http://localhost:3000
```

`frontend/.env.local` already points `NEXT_PUBLIC_API_URL` at `http://localhost:8000`.

## 3. Using it

1. Open http://localhost:3000 -- the Dashboard shows live Nifty/Midcap/Smallcap/VIX
   data immediately (no key needed for this part).
2. Click **Run analysis now**. This runs the full 9-agent pipeline: market regime,
   quant screening, then per-candidate fundamental/technical/events analysis, risk
   gating, and a Devil's Advocate challenge. Takes a few minutes depending on how
   many candidates survive screening and which model you chose.
3. Check **Ideas** for the resulting picks, **Agent Log** for the full reasoning
   trail behind them, and **Track Record** once ideas have been open long enough to
   hit a target/stop (click "Refresh outcomes" to check now).
4. **Settings** holds the kill switch, risk caps, and paper capital used for
   position sizing.

A scheduler also runs this automatically on weekdays: ~9:00 AM IST (pre-market) and
~3:45 PM IST (post-market, plus a ledger refresh) -- see `app/scheduler.py`.

## Risk survival mechanics

Three pieces work together so the system de-risks itself automatically rather than
chasing a return target -- methodology adapted from
[tradermonty/claude-trading-skills](https://github.com/tradermonty/claude-trading-skills):

- **Drawdown Circuit Breaker** (`app/agents/drawdown_circuit_breaker.py`) -- checked
  before anything else in every run. Reads ONLY realized, closed-trade outcomes from
  the ledger and halts new idea generation on a daily/weekly/monthly loss limit or a
  losing streak. No idea the pipeline could produce can override this.
- **Exposure Ceiling** (`app/agents/exposure_ceiling.py`) -- turns the Market Regime
  Agent's qualitative read + India VIX into a hard numeric cap on new position sizing
  (e.g. a defensive regime with elevated VIX can cap new exposure at 25% of normal).
- **Kelly-Informed Sizing** (`app/agents/risk_manager.py`) -- once a tier has enough
  closed trades, half-Kelly sizing (derived from that tier's real hit rate and avg
  win/loss) can only ever *shrink* the position below your fixed risk cap, never grow
  it past it. A tier with a negative realized edge gets sized to zero.

All three are visible live in the UI: the **Dashboard**'s circuit-breaker banner and
exposure-ceiling readout, and **Settings**' Drawdown Circuit Breaker / Kelly-Informed
Sizing cards.

## Weekly income target

`Settings > Weekly Income Target` lets you set a ₹/week goal (shown on the
**Dashboard** and **Track Record** pages as a bar chart of REALIZED rupee P&L per
week against that target). This is honest reporting only -- it is never read by the
orchestrator or the Risk Manager, so the system can never "try harder" to hit the
number by taking on more risk. A week can, and will, miss the target; the app will
say so rather than hide it.

**No feature in this app can guarantee a fixed weekly return, in any market
condition.** A weekly ₹ target implies an annualized return requirement (e.g.
₹5,000/week on ₹10L capital ≈ 26%/year) that is aggressive by normal equity-market
standards and is explicitly not promised anywhere in the agent prompts or UI copy.

## Known limitations

- **Tiering is a proxy.** Large/Mid/Small is NIFTY 500 stocks ranked by live market
  cap, not the official twice-yearly SEBI/AMFI classification.
- **No Screener.in fundamentals.** Fundamentals come from Yahoo Finance (`.NS`
  tickers) only, per an explicit choice to avoid a login dependency. Less rich than
  Screener but zero credential risk.
- **No live corporate-announcements/earnings-calendar feed.** The Events &
  Sentiment Agent is explicitly told this and refuses to invent specific dates --
  check its output's `data_limitation_acknowledged` field.
- **No broker/MCP integration yet.** Portfolio page and Portfolio Agent are real
  code paths but report "not connected" until a broker is wired in as a follow-up.
- **Ledger horizon-expiry is a fixed duration per horizon type** (6 weeks swing / 6
  months positional / 12 months long-term), not the free-text `expected_holding_period`
  label itself.
- **Scheduler has no NSE holiday calendar** -- it skips weekends only, so it will
  also fire (harmlessly) on a weekday market holiday.
- **No git repository initialized** for this project (by request).
