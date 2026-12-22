from datetime import datetime, timezone

from app.agents.schemas import (
    Aggressiveness,
    DevilsAdvocateOutput,
    EventRiskLevel,
    EventsSentimentOutput,
    FundamentalOutput,
    MarketRegimeOutput,
    Regime,
    TechnicalOutput,
)
from app.data.models import IndexSnapshot, OHLCVBar, StockFundamentals, UniverseEntry
from app.data.provider import MarketDataService
from app.db.models import (
    AnalysisRun,
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    RunStatus,
    Setting,
    Tier,
)
from app.orchestrator import ChiefStrategist
from tests.fake_llm import ScriptedLLMProvider
from tests.fake_price_provider import FakeFullPriceProvider, FakeUniverseProvider


def _bars(start_price: float, days: int = 260, step: float = 0.4) -> list[OHLCVBar]:
    return [
        OHLCVBar(
            date=f"2026-{(i // 28) % 12 + 1:02d}-{(i % 28) + 1:02d}",
            open=start_price + i * step,
            high=(start_price + i * step) * 1.01,
            low=(start_price + i * step) * 0.99,
            close=start_price + i * step,
            volume=500000,
        )
        for i in range(days)
    ]


def _index_snapshot(name: str) -> IndexSnapshot:
    bars = _bars(100, days=260, step=0.1)
    return IndexSnapshot(name=name, yf_symbol="^TEST", last_close=bars[-1].close, change_pct=0.5, bars=bars, as_of=datetime.now(timezone.utc))


def _build_strategist(db_session, devils_action="keep"):
    entries = [UniverseEntry(symbol="GOODCO", yf_symbol="GOODCO.NS", name="Good Co", industry="IT")]
    universe_provider = FakeUniverseProvider(entries)

    stock_bars = _bars(100, days=260, step=0.4)  # strong uptrend -> golden_cross, decent momentum

    price_provider = FakeFullPriceProvider(
        index_snapshots={
            "NIFTY50": _index_snapshot("NIFTY50"),
            "NIFTY_MIDCAP150": _index_snapshot("NIFTY_MIDCAP150"),
            "NIFTY_SMALLCAP250": _index_snapshot("NIFTY_SMALLCAP250"),
            "INDIA_VIX": _index_snapshot("INDIA_VIX"),
        },
        market_caps={"GOODCO.NS": 9_000_000_000_000.0},  # comfortably Large tier
        ohlcv={"GOODCO.NS": stock_bars},
        fundamentals={"GOODCO.NS": StockFundamentals(trailing_pe=20.0, debt_to_equity=15.0, return_on_equity=0.3)},
    )
    market_data_service = MarketDataService(universe_provider=universe_provider, price_provider=price_provider)

    last_price = stock_bars[-1].close
    entry_low = round(last_price - 2, 2)
    entry_high = round(last_price + 2, 2)
    stop_loss = round(last_price - 10, 2)

    llm = ScriptedLLMProvider(
        {
            MarketRegimeOutput: MarketRegimeOutput(
                regime=Regime.BULLISH,
                small_cap_aggressiveness=Aggressiveness.MEDIUM,
                rationale="Broad uptrend.",
                key_signals=["Nifty above DMAs"],
            ),
            FundamentalOutput: FundamentalOutput(
                quality_score=0.8,
                growth_durability="Durable.",
                valuation_view="Reasonable.",
                red_flags=[],
                summary="High quality compounder with clean balance sheet.",
            ),
            TechnicalOutput: TechnicalOutput(
                commentary="Strong uptrend, healthy pullback entry.",
                entry_low=entry_low,
                entry_high=entry_high,
                stop_loss=stop_loss,
                key_levels=["Support near recent swing low"],
            ),
            EventsSentimentOutput: EventsSentimentOutput(
                event_risk_level=EventRiskLevel.LOW,
                notes=["No live feed; generic low risk assumed."],
                data_limitation_acknowledged=True,
            ),
            DevilsAdvocateOutput: DevilsAdvocateOutput(
                bear_case="Valuation could compress if growth slows.",
                counterpoints=["Balance sheet strength cushions downside."],
                bear_case_convincing=(devils_action != "keep"),
                recommended_action=devils_action,
            ),
        }
    )

    strategist = ChiefStrategist(db=db_session, llm=llm, market_data_service=market_data_service)
    db_session.add(Setting())
    db_session.commit()
    return strategist


def test_full_run_accepts_idea_and_writes_ledger(db_session):
    strategist = _build_strategist(db_session, devils_action="keep")
    run = strategist.run_full_analysis()

    assert run.status == RunStatus.COMPLETED
    assert run.regime == "bullish"

    ideas = db_session.query(Idea).filter_by(run_id=run.id).all()
    assert len(ideas) == 1
    idea = ideas[0]
    assert idea.symbol == "GOODCO"
    assert idea.risk_reward >= 2.0

    ledger_entries = db_session.query(LedgerEntry).filter_by(idea_id=idea.id).all()
    assert len(ledger_entries) == 1
    assert ledger_entries[0].quantity > 0

    assert run.exposure_ceiling_pct is not None
    assert run.circuit_breaker_state == "allowed"
    assert "risk_manager" in idea.agent_votes

    log_messages = [e.agent_name for e in run.log_entries]
    assert "Drawdown Circuit Breaker" in log_messages
    assert "Market Regime Agent" in log_messages
    assert "Exposure Ceiling Calculator" in log_messages
    assert "Risk Manager Agent" in log_messages
    assert "Devil's Advocate Agent" in log_messages


def test_devils_advocate_drop_prevents_persistence(db_session):
    strategist = _build_strategist(db_session, devils_action="drop")
    run = strategist.run_full_analysis()

    assert run.status == RunStatus.COMPLETED
    ideas = db_session.query(Idea).filter_by(run_id=run.id).all()
    assert len(ideas) == 0


def test_circuit_breaker_halts_run_before_any_llm_calls(db_session):
    """A tripped circuit breaker must stop the run before Market Regime (or any
    other LLM-backed agent) is ever called -- not just before ideas are saved."""

    strategist = _build_strategist(db_session, devils_action="keep")

    setting = db_session.query(Setting).first()
    setting.max_daily_loss_pct = 1.0
    db_session.commit()

    bad_idea = Idea(
        symbol="BADCO",
        name="Bad Co",
        tier=Tier.LARGE,
        sector="Test",
        thesis="t",
        entry_range_low=100,
        entry_range_high=105,
        target_1=120,
        stop_loss=90,
        expected_holding_period="2-6 weeks",
        horizon_type=HorizonType.SWING,
        risk_reward=2.0,
        confidence_label=ConfidenceLabel.MEDIUM,
        confidence_score=0.5,
        bear_case="b",
        invalidation_condition="i",
        data_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(bad_idea)
    db_session.commit()
    db_session.refresh(bad_idea)

    db_session.add(
        LedgerEntry(
            idea_id=bad_idea.id,
            entry_price=100,
            target=120,
            stop=90,
            quantity=10,
            horizon="2-6 weeks",
            status=LedgerStatus.STOPPED_OUT,
            outcome_pct=-5.0,
            closed_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    def boom_if_called(*args, **kwargs):
        raise AssertionError("Market Regime Agent must not be called while the circuit breaker is halted")

    strategist.market_regime_agent.analyze = boom_if_called

    run = strategist.run_full_analysis()

    assert run.status == RunStatus.COMPLETED  # a halt is a legitimate outcome, not a failure
    assert run.circuit_breaker_state == "halted"
    assert run.regime is None  # never reached the regime step
    assert db_session.query(Idea).filter_by(run_id=run.id).count() == 0

    log_messages = [e.agent_name for e in run.log_entries]
    assert "Drawdown Circuit Breaker" in log_messages
    assert "Market Regime Agent" not in log_messages


def test_run_failure_is_recorded_not_raised(db_session):
    strategist = _build_strategist(db_session, devils_action="keep")

    def boom(*args, **kwargs):
        raise RuntimeError("simulated failure")

    strategist.market_regime_agent.analyze = boom

    run = strategist.run_full_analysis()

    assert run.status == RunStatus.FAILED
    assert "simulated failure" in run.error_message
