"""Universe & Screening Agent -- deliberately NOT an LLM call. Ranking ~500 stocks by
quantitative momentum/liquidity is arithmetic, not judgment; running it through an LLM
would be slower, costlier, and no more correct. It still participates in the agent
pipeline and Agent Log with a transparent, reproducible reasoning trail (the criteria
and scores used), satisfying the traceability requirement without needing a model call.
"""

from __future__ import annotations

from app.data.models import StockSnapshot, Tier
from app.screening.scoring import momentum_score

SHORTLIST_SIZE_PER_TIER = {
    Tier.LARGE: 8,
    Tier.MID: 8,
    Tier.SMALL: 6,  # smaller shortlist for Small -- stricter per spec
}


class ScreeningResult:
    def __init__(self, tier: Tier, candidates: list[tuple[StockSnapshot, float]], total_considered: int):
        self.tier = tier
        self.candidates = candidates  # (snapshot, momentum_score) sorted desc
        self.total_considered = total_considered

    def reasoning_trail(self) -> str:
        top = ", ".join(f"{s.symbol} ({score})" for s, score in self.candidates[:5])
        return (
            f"{self.tier.value}: ranked {self.total_considered} liquidity-passing candidates "
            f"by momentum score (trend + RSI positioning + relative strength + proximity to "
            f"52w high). Top picks: {top}."
        )


class UniverseScreeningAgent:
    name = "Universe & Screening Agent"

    def screen(self, snapshots: list[StockSnapshot], index_closes_by_tier: dict | None = None) -> dict[Tier, ScreeningResult]:
        by_tier: dict[Tier, list[StockSnapshot]] = {Tier.LARGE: [], Tier.MID: [], Tier.SMALL: []}
        for s in snapshots:
            if s.tier is not None:
                by_tier[s.tier].append(s)

        results = {}
        for tier, stocks in by_tier.items():
            scored = [(s, momentum_score(s.bars)) for s in stocks if s.bars]
            scored.sort(key=lambda pair: pair[1], reverse=True)
            top_n = scored[: SHORTLIST_SIZE_PER_TIER[tier]]
            results[tier] = ScreeningResult(tier=tier, candidates=top_n, total_considered=len(scored))

        return results
