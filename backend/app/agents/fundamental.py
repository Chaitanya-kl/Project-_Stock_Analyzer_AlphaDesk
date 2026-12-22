from app.agents.base import LLMAgent
from app.agents.schemas import FundamentalOutput
from app.data.models import StockFundamentals, StockSnapshot

SYSTEM_PROMPT = """You are the Fundamental Analyst Agent on an Indian equity research
desk. You assess business quality, growth durability, balance sheet health, and
valuation using only the data points given to you. You NEVER invent a number you
weren't given (no fabricated ROE, debt figures, or promoter pledge data). If a field is
None/missing, explicitly note it in confidence_note and factor the gap into a lower
quality_score rather than guessing a plausible-sounding value. Flag red flags: high or
rising debt-to-equity, negative/absent free cash flow alongside reported profit growth,
and any other inconsistency visible in the given data."""


def _fundamentals_facts(symbol: str, name: str, industry: str, market_cap: float | None, f: StockFundamentals | None) -> dict:
    if f is None:
        return {"symbol": symbol, "name": name, "industry": industry, "market_cap": market_cap, "fundamentals": "UNAVAILABLE"}
    return {
        "symbol": symbol,
        "name": name,
        "industry": industry,
        "market_cap": market_cap,
        "trailing_pe": f.trailing_pe,
        "price_to_book": f.price_to_book,
        "debt_to_equity": f.debt_to_equity,
        "return_on_equity": f.return_on_equity,
        "revenue_growth": f.revenue_growth,
        "earnings_growth": f.earnings_growth,
        "held_percent_insiders": f.held_percent_insiders,
        "free_cashflow": f.free_cashflow,
    }


class FundamentalAnalystAgent(LLMAgent):
    name = "Fundamental Analyst Agent"

    def analyze(self, snapshot: StockSnapshot) -> FundamentalOutput:
        facts = _fundamentals_facts(snapshot.symbol, snapshot.name, snapshot.industry, snapshot.market_cap, snapshot.fundamentals)
        user_prompt = (
            f"Fundamental data for {snapshot.symbol} ({snapshot.name}), sector {snapshot.industry}:\n"
            f"{facts}\n\n"
            "Assess business quality, growth durability, valuation vs what a reasonable "
            "peer multiple would be for this sector, and flag any red flags. If "
            "'fundamentals' is UNAVAILABLE, quality_score must be <= 0.3 and "
            "confidence_note must say data was unavailable."
        )
        return self.llm.generate_structured(SYSTEM_PROMPT, user_prompt, FundamentalOutput)
