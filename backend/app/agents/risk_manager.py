"""Risk Manager Agent -- deliberately NOT an LLM call. Position sizing and the
minimum 1:2 risk-reward gate are arithmetic with real money consequences; they must
be exact every time, not "usually right." An LLM adds latency and a small chance of
arithmetic error for zero benefit here.

Sizing combines two inputs:
1. A fixed-fractional cap (Setting.max_risk_per_trade_pct) -- always enforced as a
   hard ceiling, set by the user.
2. An optional half-Kelly estimate derived from this tier's ACTUAL closed-trade
   history in the Track Record Ledger (via ReviewerLedgerAgent), once there are
   enough closed trades for the estimate to mean anything.

Kelly can only ever shrink the position below the fixed cap, never grow it past the
cap -- this is a deliberate asymmetry. Classic full-Kelly is notorious for
over-betting on small, noisy samples; half-Kelly tempers that but still shouldn't be
trusted to size UP past a user-configured hard limit. The net effect the user wants
("survive bear markets, size off the real track record") comes from the floor
Kelly puts under reckless sizing after a losing stretch, not from any upside it
could otherwise justify. If a tier's realized expectancy is negative, half-Kelly
floors at 0%, which mechanically stops sizing new positions in a tier that is
genuinely losing money -- that is the point.

Methodology (half-Kelly formula, fixed-fractional/ATR sizing shape) adapted from
tradermonty/claude-trading-skills' position-sizer skill.
"""

from __future__ import annotations

from app.agents.schemas import RiskDecision

MIN_RISK_REWARD = 2.0


def half_kelly_risk_pct(hit_rate: float, avg_win_pct: float, avg_loss_pct: float) -> float:
    """Half-Kelly % of capital to risk, from this tier's realized win rate and
    average win/loss magnitudes. Floors at 0 for a non-positive edge. avg_loss_pct
    is expected as the stored ledger value, which is negative or zero."""

    if avg_loss_pct >= 0 or avg_win_pct <= 0:
        return 0.0

    reward_to_risk = avg_win_pct / abs(avg_loss_pct)
    if reward_to_risk <= 0:
        return 0.0

    kelly_pct = hit_rate - (1 - hit_rate) / reward_to_risk
    kelly_pct = max(0.0, kelly_pct) * 100
    return round(kelly_pct / 2, 3)


class RiskManagerAgent:
    name = "Risk Manager Agent"

    def evaluate(
        self,
        entry_price: float,
        target_price: float,
        stop_loss: float,
        capital: float,
        max_risk_per_trade_pct: float,
        kelly_hit_rate: float | None = None,
        kelly_avg_win_pct: float | None = None,
        kelly_avg_loss_pct: float | None = None,
        kelly_sample_size: int = 0,
        kelly_min_sample_size: int = 10,
    ) -> RiskDecision:
        risk_per_share = entry_price - stop_loss
        reward_per_share = target_price - entry_price

        if risk_per_share <= 0:
            return RiskDecision(
                approved=False,
                risk_reward=0.0,
                position_size_shares=0,
                capital_at_risk=0.0,
                rejection_reason="Stop-loss is not below entry price -- invalid setup.",
            )

        risk_reward = round(reward_per_share / risk_per_share, 2)

        if risk_reward < MIN_RISK_REWARD:
            return RiskDecision(
                approved=False,
                risk_reward=risk_reward,
                position_size_shares=0,
                capital_at_risk=0.0,
                rejection_reason=f"Risk-reward {risk_reward} is below the minimum {MIN_RISK_REWARD}.",
            )

        effective_risk_pct = max_risk_per_trade_pct
        sizing_method = "fixed_fractional"

        if (
            kelly_sample_size >= kelly_min_sample_size
            and kelly_hit_rate is not None
            and kelly_avg_win_pct is not None
            and kelly_avg_loss_pct is not None
        ):
            kelly_pct = half_kelly_risk_pct(kelly_hit_rate, kelly_avg_win_pct, kelly_avg_loss_pct)
            if kelly_pct < effective_risk_pct:
                effective_risk_pct = kelly_pct
                sizing_method = "half_kelly"

        max_risk_amount = capital * (effective_risk_pct / 100)
        position_size = int(max_risk_amount // risk_per_share)
        capital_at_risk = round(position_size * risk_per_share, 2)

        if position_size <= 0:
            reason = (
                "Computed position size is zero at the configured risk cap."
                if sizing_method == "fixed_fractional"
                else "This tier's realized track record gives it zero Kelly-sized risk budget "
                "right now -- the strategy here has not shown a positive edge yet."
            )
            return RiskDecision(
                approved=False,
                risk_reward=risk_reward,
                position_size_shares=0,
                capital_at_risk=0.0,
                risk_pct_used=round(effective_risk_pct, 3),
                sizing_method=sizing_method,
                rejection_reason=reason,
            )

        return RiskDecision(
            approved=True,
            risk_reward=risk_reward,
            position_size_shares=position_size,
            capital_at_risk=capital_at_risk,
            risk_pct_used=round(effective_risk_pct, 3),
            sizing_method=sizing_method,
            rejection_reason=None,
        )
