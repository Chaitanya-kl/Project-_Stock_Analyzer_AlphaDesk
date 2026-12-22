"""Chief Strategist: coordinates all agents into a full analysis run and persists
the surviving ideas. Every step is logged to AgentLogEntry so the Agent Log UI can
show exactly which agent said what, and every idea is traceable back to the run that
produced it (which agents voted, what data was used, when).

Rejection is a first-class outcome, not a failure: ideas can be dropped for a weak
risk-reward (Risk Manager) or an unanswered bear case (Devil's Advocate), and both are
logged with their reason rather than silently discarded.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.agents.devils_advocate import DevilsAdvocateAgent
from app.agents.drawdown_circuit_breaker import DrawdownCircuitBreakerAgent
from app.agents.events_sentiment import EventsSentimentAgent
from app.agents.exposure_ceiling import ExposureCeilingCalculator
from app.agents.fundamental import FundamentalAnalystAgent
from app.agents.market_regime import MarketRegimeAgent
from app.agents.portfolio import PortfolioAgent
from app.agents.reviewer_ledger import ReviewerLedgerAgent
from app.agents.risk_manager import RiskManagerAgent
from app.agents.technical import TechnicalAnalystAgent
from app.agents.universe_screening import UniverseScreeningAgent
from app.data.price_provider import INDEXES, PriceProvider
from app.data.provider import MarketDataService
from app.db.models import (
    AgentLogEntry,
    AnalysisRun,
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    RunStatus,
    Setting,
    Tier,
)
from app.llm.base import LLMProvider
from app.screening.scoring import propose_targets

logger = logging.getLogger(__name__)

TIER_HORIZON_DEFAULT = {
    Tier.LARGE: HorizonType.POSITIONAL,
    Tier.MID: HorizonType.POSITIONAL,
    Tier.SMALL: HorizonType.SWING,
}

TIER_HOLDING_PERIOD_LABEL = {
    HorizonType.SWING: "2-6 weeks",
    HorizonType.POSITIONAL: "2-6 months",
    HorizonType.LONG_TERM: "6-18 months",
}

TIER_INDEX_NAME = {
    Tier.LARGE: "NIFTY50",
    Tier.MID: "NIFTY_MIDCAP150",
    Tier.SMALL: "NIFTY_SMALLCAP250",
}


class ChiefStrategist:
    def __init__(self, db: Session, llm: LLMProvider, market_data_service: MarketDataService | None = None):
        self.db = db
        self.llm = llm
        self.market_data_service = market_data_service or MarketDataService()
        self.price_provider = self.market_data_service.price_provider

        self.circuit_breaker_agent = DrawdownCircuitBreakerAgent(db)
        self.market_regime_agent = MarketRegimeAgent(llm)
        self.exposure_calculator = ExposureCeilingCalculator()
        self.screening_agent = UniverseScreeningAgent()
        self.fundamental_agent = FundamentalAnalystAgent(llm)
        self.technical_agent = TechnicalAnalystAgent(llm)
        self.events_agent = EventsSentimentAgent(llm)
        self.risk_agent = RiskManagerAgent()
        self.reviewer_ledger_agent = ReviewerLedgerAgent(db)
        self.devils_advocate_agent = DevilsAdvocateAgent(llm)
        self.portfolio_agent = PortfolioAgent()

    def _log(self, run: AnalysisRun, agent_name: str, message: str, symbol: str | None = None) -> None:
        entry = AgentLogEntry(run_id=run.id, agent_name=agent_name, symbol=symbol, message=message)
        self.db.add(entry)
        self.db.commit()

    def _get_settings(self) -> Setting:
        setting = self.db.query(Setting).first()
        if setting is None:
            setting = Setting()
            self.db.add(setting)
            self.db.commit()
            self.db.refresh(setting)
        return setting

    def run_full_analysis(self, run: AnalysisRun | None = None) -> AnalysisRun:
        """Runs the full pipeline. Pass an existing AnalysisRun (e.g. one already
        created synchronously so the API can return its id immediately) to continue
        it, or omit to create and run one in a single call."""

        if run is None:
            run = AnalysisRun(status=RunStatus.RUNNING)
            self.db.add(run)
            self.db.commit()
            self.db.refresh(run)

        try:
            self._run(run)
            run.status = RunStatus.COMPLETED
        except Exception as exc:  # noqa: BLE001 - a failed run must be visible, not silently lost
            logger.exception("Analysis run %s failed", run.id)
            run.status = RunStatus.FAILED
            run.error_message = str(exc)
        finally:
            run.finished_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(run)

        return run

    def _run(self, run: AnalysisRun) -> None:
        settings = self._get_settings()

        # --- Step 0: Drawdown circuit breaker -- checked BEFORE anything else.
        # No idea this run could produce is allowed to override an account-level
        # loss limit or losing-streak cooldown computed from real, closed outcomes.
        circuit_decision = self.circuit_breaker_agent.evaluate(settings)
        run.circuit_breaker_state = circuit_decision.state.value
        self._log(
            run,
            self.circuit_breaker_agent.name,
            f"State: {circuit_decision.state.value} | daily_loss={circuit_decision.daily_loss_pct}% "
            f"weekly_loss={circuit_decision.weekly_loss_pct}% monthly_loss={circuit_decision.monthly_loss_pct}% "
            f"losing_streak={circuit_decision.current_losing_streak} | {'; '.join(circuit_decision.reasons)}",
        )
        if not circuit_decision.trading_allowed:
            self._log(
                run,
                "Chief Strategist",
                f"Run halted before screening: circuit breaker is {circuit_decision.state.value}. "
                "No new ideas will be generated until it releases"
                + (f" ({circuit_decision.releases_at.isoformat()})." if circuit_decision.releases_at else "."),
            )
            return

        # --- Step 1: Market regime ---
        index_snapshots = {name: self.price_provider.get_index_snapshot(name) for name in INDEXES}
        regime_output = self.market_regime_agent.analyze(index_snapshots)
        run.regime = regime_output.regime.value
        self._log(
            run,
            self.market_regime_agent.name,
            f"Regime: {regime_output.regime.value} | small-cap aggressiveness: "
            f"{regime_output.small_cap_aggressiveness.value} | {regime_output.rationale}",
        )

        vix_snapshot = index_snapshots.get("INDIA_VIX")
        exposure_decision = self.exposure_calculator.calculate(
            regime=regime_output.regime,
            small_cap_aggressiveness=regime_output.small_cap_aggressiveness,
            vix_level=vix_snapshot.last_close if vix_snapshot else None,
        )
        run.exposure_ceiling_pct = exposure_decision.exposure_ceiling_pct
        self._log(
            run,
            self.exposure_calculator.name,
            f"Exposure ceiling: {exposure_decision.exposure_ceiling_pct}% of normal position sizing. "
            f"{' '.join(exposure_decision.notes)}",
        )

        # --- Step 2: Universe + liquidity filter ---
        snapshots, freshness = self.market_data_service.build_universe_snapshot()
        run.data_is_stale = freshness.is_stale
        run.data_freshness_note = freshness.note
        self._log(run, "Data Layer", f"Universe size {len(snapshots)}. {freshness.note}")

        filtered = self.market_data_service.liquidity_filtered(snapshots)
        self._log(run, "Data Layer", f"{len(filtered)} of {len(snapshots)} stocks passed liquidity filters.")

        # --- Step 3: Quant screening per tier ---
        screening_results = self.screening_agent.screen(filtered)
        for tier, result in screening_results.items():
            self._log(run, self.screening_agent.name, result.reasoning_trail())

        # --- Step 4: Deep-dive per shortlisted candidate ---
        for tier, result in screening_results.items():
            index_bars = index_snapshots.get(TIER_INDEX_NAME[tier])
            index_bars_list = index_bars.bars if index_bars else None

            for snapshot, mom_score in result.candidates:
                self._evaluate_candidate(run, tier, snapshot, mom_score, index_bars_list, settings, exposure_decision)

        # --- Step 5: Portfolio (dormant, no broker) ---
        portfolio_review = self.portfolio_agent.review()
        self._log(run, self.portfolio_agent.name, portfolio_review.message)

    def _evaluate_candidate(self, run, tier, snapshot, mom_score, index_bars_list, settings, exposure_decision) -> None:
        symbol = snapshot.symbol

        # Enrich with fundamentals only now -- expensive call, only for shortlisted names.
        fundamentals = self.price_provider.get_fundamentals(snapshot.yf_symbol)
        snapshot.fundamentals = fundamentals

        fundamental_output = self.fundamental_agent.analyze(snapshot)
        self._log(run, self.fundamental_agent.name, fundamental_output.summary, symbol=symbol)

        technical_output = self.technical_agent.analyze(symbol, snapshot.bars, index_bars_list)
        self._log(run, self.technical_agent.name, technical_output.commentary, symbol=symbol)

        horizon_type = TIER_HORIZON_DEFAULT[tier]
        events_output = self.events_agent.analyze(symbol, snapshot.industry, horizon_type.value)
        self._log(
            run,
            self.events_agent.name,
            f"Event risk: {events_output.event_risk_level.value}. {'; '.join(events_output.notes)}",
            symbol=symbol,
        )

        entry_mid = (technical_output.entry_low + technical_output.entry_high) / 2
        if technical_output.stop_loss >= entry_mid:
            self._log(
                run,
                self.risk_agent.name,
                "Rejected: technical stop-loss is not below entry price.",
                symbol=symbol,
            )
            return

        target_1, target_2 = propose_targets(entry_mid, technical_output.stop_loss, snapshot.bars)

        # Exposure ceiling (from regime + VIX) scales the configured risk cap down
        # before Kelly or fixed-fractional sizing ever runs -- a 'defensive' regime
        # with a high VIX can shrink every new position well below the user's
        # normal 1-2% risk-per-trade setting, independent of this stock's setup.
        exposure_scaled_risk_pct = settings.max_risk_per_trade_pct * (exposure_decision.exposure_ceiling_pct / 100)

        kelly_hit_rate = kelly_avg_win = kelly_avg_loss = None
        kelly_sample_size = 0
        if settings.use_kelly_sizing:
            ledger_stats = self.reviewer_ledger_agent.stats_for_tier(tier)
            kelly_sample_size = ledger_stats.closed_ideas
            kelly_hit_rate = ledger_stats.hit_rate
            kelly_avg_win = ledger_stats.avg_win_pct
            kelly_avg_loss = ledger_stats.avg_loss_pct

        risk_decision = self.risk_agent.evaluate(
            entry_price=entry_mid,
            target_price=target_1,
            stop_loss=technical_output.stop_loss,
            capital=settings.paper_capital,
            max_risk_per_trade_pct=exposure_scaled_risk_pct,
            kelly_hit_rate=kelly_hit_rate,
            kelly_avg_win_pct=kelly_avg_win,
            kelly_avg_loss_pct=kelly_avg_loss,
            kelly_sample_size=kelly_sample_size,
            kelly_min_sample_size=settings.kelly_min_sample_size,
        )
        self._log(
            run,
            self.risk_agent.name,
            f"RR={risk_decision.risk_reward}, approved={risk_decision.approved}, "
            f"sizing={risk_decision.sizing_method} ({risk_decision.risk_pct_used}% risked, "
            f"exposure ceiling {exposure_decision.exposure_ceiling_pct}%)"
            + (f", reason={risk_decision.rejection_reason}" if not risk_decision.approved else ""),
            symbol=symbol,
        )
        if not risk_decision.approved:
            return

        idea_draft = {
            "symbol": symbol,
            "tier": tier.value,
            "sector": snapshot.industry,
            "fundamental_summary": fundamental_output.summary,
            "fundamental_red_flags": fundamental_output.red_flags,
            "technical_commentary": technical_output.commentary,
            "entry_low": technical_output.entry_low,
            "entry_high": technical_output.entry_high,
            "target_1": target_1,
            "target_2": target_2,
            "stop_loss": technical_output.stop_loss,
            "event_risk": events_output.event_risk_level.value,
        }
        devils_output = self.devils_advocate_agent.challenge(idea_draft)
        self._log(
            run,
            self.devils_advocate_agent.name,
            f"{devils_output.recommended_action}: {devils_output.bear_case}",
            symbol=symbol,
        )

        if devils_output.recommended_action == "drop":
            return

        confidence_score = self._compute_confidence(fundamental_output, mom_score, events_output, devils_output)
        confidence_label = self._confidence_label(confidence_score)

        thesis = f"{fundamental_output.summary} {technical_output.commentary}".strip()[:950]
        key_catalysts = technical_output.key_levels[:5]
        key_risks = (fundamental_output.red_flags + events_output.notes)[:5]

        idea = Idea(
            run_id=run.id,
            symbol=symbol,
            name=snapshot.name,
            tier=tier,
            sector=snapshot.industry,
            thesis=thesis,
            entry_range_low=technical_output.entry_low,
            entry_range_high=technical_output.entry_high,
            target_1=target_1,
            target_2=target_2,
            stop_loss=technical_output.stop_loss,
            expected_holding_period=TIER_HOLDING_PERIOD_LABEL[horizon_type],
            horizon_type=horizon_type,
            risk_reward=risk_decision.risk_reward,
            confidence_label=confidence_label,
            confidence_score=confidence_score,
            key_catalysts=key_catalysts,
            key_risks=key_risks,
            bear_case=devils_output.bear_case,
            invalidation_condition=f"Daily close below stop-loss ({technical_output.stop_loss}).",
            data_timestamp=snapshot.fetched_at,
            agent_votes={
                "fundamental": {"quality_score": fundamental_output.quality_score},
                "technical": {"momentum_score": mom_score},
                "events": {"risk_level": events_output.event_risk_level.value},
                "risk_manager": {
                    "sizing_method": risk_decision.sizing_method,
                    "risk_pct_used": risk_decision.risk_pct_used,
                    "exposure_ceiling_pct": exposure_decision.exposure_ceiling_pct,
                },
                "devils_advocate": {
                    "action": devils_output.recommended_action,
                    "convincing": devils_output.bear_case_convincing,
                },
            },
        )
        self.db.add(idea)
        self.db.commit()
        self.db.refresh(idea)

        ledger_entry = LedgerEntry(
            idea_id=idea.id,
            entry_price=entry_mid,
            target=target_1,
            stop=technical_output.stop_loss,
            quantity=risk_decision.position_size_shares,
            horizon=idea.expected_holding_period,
        )
        self.db.add(ledger_entry)
        self.db.commit()

        self._log(run, "Chief Strategist", f"Idea accepted: {symbol} ({confidence_label.value} confidence).", symbol=symbol)

    @staticmethod
    def _compute_confidence(fundamental_output, mom_score, events_output, devils_output) -> float:
        score = fundamental_output.quality_score * 0.4 + mom_score * 0.35

        event_penalty = {"Low": 0.0, "Med": 0.05, "High": 0.15}
        score -= event_penalty.get(events_output.event_risk_level.value, 0.05)

        if devils_output.recommended_action == "downgrade":
            score *= 0.75
        elif devils_output.bear_case_convincing:
            score *= 0.85

        return round(max(0.0, min(score + 0.25, 1.0)), 3)

    @staticmethod
    def _confidence_label(score: float) -> ConfidenceLabel:
        if score >= 0.65:
            return ConfidenceLabel.HIGH
        if score >= 0.4:
            return ConfidenceLabel.MEDIUM
        return ConfidenceLabel.LOW
