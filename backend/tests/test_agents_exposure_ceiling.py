from app.agents.exposure_ceiling import ExposureCeilingCalculator
from app.agents.schemas import Aggressiveness, Regime


def test_bullish_high_aggressiveness_full_exposure():
    calc = ExposureCeilingCalculator()
    decision = calc.calculate(Regime.BULLISH, Aggressiveness.HIGH, vix_level=12.0)
    assert decision.exposure_ceiling_pct == 100.0


def test_defensive_low_aggressiveness_minimal_exposure():
    calc = ExposureCeilingCalculator()
    decision = calc.calculate(Regime.DEFENSIVE, Aggressiveness.LOW, vix_level=12.0)
    assert decision.exposure_ceiling_pct == 5.0  # 25 base - 20 aggressiveness


def test_elevated_vix_reduces_exposure():
    calc = ExposureCeilingCalculator()
    normal = calc.calculate(Regime.NEUTRAL, Aggressiveness.MEDIUM, vix_level=15.0)
    elevated = calc.calculate(Regime.NEUTRAL, Aggressiveness.MEDIUM, vix_level=22.0)
    assert elevated.exposure_ceiling_pct < normal.exposure_ceiling_pct


def test_panic_vix_caps_exposure_regardless_of_regime():
    calc = ExposureCeilingCalculator()
    decision = calc.calculate(Regime.BULLISH, Aggressiveness.HIGH, vix_level=35.0)
    assert decision.exposure_ceiling_pct <= 25.0


def test_missing_vix_does_not_crash():
    calc = ExposureCeilingCalculator()
    decision = calc.calculate(Regime.CAUTIOUS, Aggressiveness.MEDIUM, vix_level=None)
    assert decision.vix_level is None
    assert 0 <= decision.exposure_ceiling_pct <= 100


def test_ceiling_never_negative_or_over_100():
    calc = ExposureCeilingCalculator()
    worst = calc.calculate(Regime.DEFENSIVE, Aggressiveness.LOW, vix_level=50.0)
    assert 0 <= worst.exposure_ceiling_pct <= 100
