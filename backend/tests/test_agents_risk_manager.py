from app.agents.risk_manager import RiskManagerAgent, half_kelly_risk_pct


def test_approves_idea_with_good_risk_reward():
    agent = RiskManagerAgent()
    decision = agent.evaluate(entry_price=100, target_price=130, stop_loss=90, capital=100000, max_risk_per_trade_pct=1.0)

    assert decision.approved is True
    assert decision.risk_reward == 3.0
    assert decision.position_size_shares == 100  # 1% of 100000 = 1000 risk / 10 risk-per-share
    assert decision.capital_at_risk == 1000.0
    assert decision.sizing_method == "fixed_fractional"
    assert decision.risk_pct_used == 1.0


def test_rejects_idea_below_minimum_risk_reward():
    agent = RiskManagerAgent()
    decision = agent.evaluate(entry_price=100, target_price=108, stop_loss=95, capital=100000, max_risk_per_trade_pct=1.0)

    assert decision.approved is False
    assert "below the minimum" in decision.rejection_reason


def test_rejects_invalid_stop_above_entry():
    agent = RiskManagerAgent()
    decision = agent.evaluate(entry_price=100, target_price=130, stop_loss=105, capital=100000, max_risk_per_trade_pct=1.0)

    assert decision.approved is False
    assert "not below entry" in decision.rejection_reason


def test_rejects_when_position_size_rounds_to_zero():
    agent = RiskManagerAgent()
    decision = agent.evaluate(entry_price=1000, target_price=1300, stop_loss=900, capital=50, max_risk_per_trade_pct=1.0)

    assert decision.approved is False
    assert decision.position_size_shares == 0


def test_half_kelly_formula_positive_edge():
    # hit_rate=0.6, R = 10/5 = 2 -> kelly = 0.6 - 0.4/2 = 0.4 -> 40% -> half = 20%
    assert half_kelly_risk_pct(hit_rate=0.6, avg_win_pct=10.0, avg_loss_pct=-5.0) == 20.0


def test_half_kelly_formula_negative_edge_floors_at_zero():
    assert half_kelly_risk_pct(hit_rate=0.3, avg_win_pct=5.0, avg_loss_pct=-10.0) == 0.0


def test_half_kelly_handles_zero_avg_loss():
    assert half_kelly_risk_pct(hit_rate=0.6, avg_win_pct=10.0, avg_loss_pct=0.0) == 0.0


def test_kelly_sizing_used_when_it_is_the_tighter_cap():
    agent = RiskManagerAgent()
    # half-Kelly here = 20% per test above, far below the configured 50% cap -> Kelly wins.
    decision = agent.evaluate(
        entry_price=100,
        target_price=130,
        stop_loss=90,
        capital=100000,
        max_risk_per_trade_pct=50.0,
        kelly_hit_rate=0.6,
        kelly_avg_win_pct=10.0,
        kelly_avg_loss_pct=-5.0,
        kelly_sample_size=15,
        kelly_min_sample_size=10,
    )

    assert decision.sizing_method == "half_kelly"
    assert decision.risk_pct_used == 20.0


def test_kelly_never_raises_risk_above_the_fixed_cap():
    agent = RiskManagerAgent()
    # half-Kelly here = 20%, ABOVE the tight 1% fixed cap -> fixed cap must still win.
    decision = agent.evaluate(
        entry_price=100,
        target_price=130,
        stop_loss=90,
        capital=100000,
        max_risk_per_trade_pct=1.0,
        kelly_hit_rate=0.6,
        kelly_avg_win_pct=10.0,
        kelly_avg_loss_pct=-5.0,
        kelly_sample_size=15,
        kelly_min_sample_size=10,
    )

    assert decision.sizing_method == "fixed_fractional"
    assert decision.risk_pct_used == 1.0


def test_kelly_ignored_below_minimum_sample_size():
    agent = RiskManagerAgent()
    decision = agent.evaluate(
        entry_price=100,
        target_price=130,
        stop_loss=90,
        capital=100000,
        max_risk_per_trade_pct=50.0,
        kelly_hit_rate=0.6,
        kelly_avg_win_pct=10.0,
        kelly_avg_loss_pct=-5.0,
        kelly_sample_size=3,  # below kelly_min_sample_size
        kelly_min_sample_size=10,
    )

    assert decision.sizing_method == "fixed_fractional"
    assert decision.risk_pct_used == 50.0


def test_negative_edge_tier_rejects_new_positions_via_kelly():
    agent = RiskManagerAgent()
    decision = agent.evaluate(
        entry_price=100,
        target_price=130,
        stop_loss=90,
        capital=100000,
        max_risk_per_trade_pct=50.0,
        kelly_hit_rate=0.3,
        kelly_avg_win_pct=5.0,
        kelly_avg_loss_pct=-10.0,
        kelly_sample_size=15,
        kelly_min_sample_size=10,
    )

    assert decision.approved is False
    assert decision.sizing_method == "half_kelly"
    assert decision.risk_pct_used == 0.0
    assert "has not shown a positive edge" in decision.rejection_reason
