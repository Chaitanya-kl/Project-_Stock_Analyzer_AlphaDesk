"""Exposure Ceiling Calculator -- deliberately NOT an LLM call. Turns the Market
Regime Agent's qualitative read (bullish/neutral/cautious/defensive +
low/medium/high small-cap aggressiveness) into a hard, numeric cap on how much new
capital may be committed this run, with an independent India VIX override.

Why this exists as a separate deterministic step rather than trusting the LLM to
"be conservative" in a bad regime: a cap that's just a number in a prompt is a
request, not a rule. This makes the de-risking undeniable and auditable -- every
position's effective risk-per-trade gets multiplied by this percentage before the
Risk Manager ever sizes a trade, so "cautious" and "defensive" regimes mechanically
produce smaller positions and fewer ideas, independent of what any single LLM call
decides to say.

Methodology adapted from tradermonty/claude-trading-skills' exposure-coach concept
(regime -> exposure ceiling), replacing its breadth/FTD/institutional-flow signal
stack (US-specific, paid-API-dependent) with the two signals AlphaDesk already has
for free: the Market Regime Agent's own read, and India VIX.
"""

from __future__ import annotations

from app.agents.schemas import Aggressiveness, ExposureDecision, Regime

REGIME_BASE_CEILING = {
    Regime.BULLISH: 100.0,
    Regime.NEUTRAL: 75.0,
    Regime.CAUTIOUS: 50.0,
    Regime.DEFENSIVE: 25.0,
}

AGGRESSIVENESS_ADJUSTMENT = {
    Aggressiveness.HIGH: 0.0,
    Aggressiveness.MEDIUM: -10.0,
    Aggressiveness.LOW: -20.0,
}

# India VIX thresholds: elevated volatility shrinks exposure further regardless of
# the LLM's regime call, and a genuine panic spike caps exposure outright.
VIX_ELEVATED_THRESHOLD = 20.0
VIX_ELEVATED_PENALTY_PCT = 15.0
VIX_PANIC_THRESHOLD = 30.0
VIX_PANIC_CEILING_CAP_PCT = 25.0


class ExposureCeilingCalculator:
    name = "Exposure Ceiling Calculator"

    def calculate(
        self,
        regime: Regime,
        small_cap_aggressiveness: Aggressiveness,
        vix_level: float | None,
    ) -> ExposureDecision:
        ceiling = REGIME_BASE_CEILING[regime]
        notes = [f"Base ceiling for {regime.value} regime: {ceiling:.0f}%."]

        ceiling += AGGRESSIVENESS_ADJUSTMENT[small_cap_aggressiveness]
        notes.append(
            f"Small-cap aggressiveness '{small_cap_aggressiveness.value}' adjustment: "
            f"{AGGRESSIVENESS_ADJUSTMENT[small_cap_aggressiveness]:+.0f}%."
        )

        if vix_level is not None:
            if vix_level >= VIX_PANIC_THRESHOLD:
                capped = min(ceiling, VIX_PANIC_CEILING_CAP_PCT)
                if capped < ceiling:
                    notes.append(
                        f"India VIX {vix_level:.1f} >= {VIX_PANIC_THRESHOLD:.0f} (panic level): "
                        f"ceiling capped at {VIX_PANIC_CEILING_CAP_PCT:.0f}% regardless of regime."
                    )
                ceiling = capped
            elif vix_level >= VIX_ELEVATED_THRESHOLD:
                ceiling -= VIX_ELEVATED_PENALTY_PCT
                notes.append(
                    f"India VIX {vix_level:.1f} >= {VIX_ELEVATED_THRESHOLD:.0f} (elevated): "
                    f"-{VIX_ELEVATED_PENALTY_PCT:.0f}% further."
                )
        else:
            notes.append("India VIX unavailable -- no volatility adjustment applied.")

        ceiling = round(max(0.0, min(ceiling, 100.0)), 1)

        return ExposureDecision(exposure_ceiling_pct=ceiling, vix_level=vix_level, notes=notes)
