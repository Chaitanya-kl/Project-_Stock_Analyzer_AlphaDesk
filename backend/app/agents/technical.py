from app.agents.schemas import TechnicalOutput
from app.agents.base import LLMAgent
from app.data.models import OHLCVBar
from app.screening.scoring import technical_summary

SYSTEM_PROMPT = """You are the Technical Analyst Agent on an Indian equity research
desk. You are given pre-computed, correct technical facts (trend state, RSI, moving
averages, 52-week range, relative strength, ATR) plus a deterministically-proposed
entry zone and stop-loss. Your job is narrative judgment on top of correct numbers,
not re-deriving them: explain what the setup means in plain terms, and either confirm
the proposed entry/stop or adjust them -- but only adjust if you have a specific
technical reason (e.g. a round-number support level, a prior swing low) and you must
set deviated_from_computed_levels=true with a one-line deviation_reason when you do.
Never propose a stop_loss above the entry zone, and never propose entry/stop levels
far (more than ~15%) from the computed proposal without strong justification."""


class TechnicalAnalystAgent(LLMAgent):
    name = "Technical Analyst Agent"

    def analyze(self, symbol: str, bars: list[OHLCVBar], index_bars: list[OHLCVBar] | None = None) -> TechnicalOutput:
        summary = technical_summary(bars, index_bars)
        if summary.get("status") != "ok":
            summary = {"status": "insufficient_data", "note": "fewer than 20 bars of price history available"}

        user_prompt = f"Computed technical facts for {symbol}:\n{summary}\n\nProvide your technical read."
        return self.llm.generate_structured(SYSTEM_PROMPT, user_prompt, TechnicalOutput)
