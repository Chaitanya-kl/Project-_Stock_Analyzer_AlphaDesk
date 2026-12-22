"""Portfolio Agent -- dormant until a broker is connected (explicitly deferred for
this build). Kept as a real class with a clear, honest "not connected" response
rather than omitted entirely, so the orchestrator and UI have a stable integration
point to light up later without a schema change."""

from __future__ import annotations

from pydantic import BaseModel


class PortfolioReview(BaseModel):
    broker_connected: bool
    message: str
    holdings_reviewed: int = 0


class PortfolioAgent:
    name = "Portfolio Agent"

    def review(self) -> PortfolioReview:
        return PortfolioReview(
            broker_connected=False,
            message=(
                "No broker is connected yet (deferred for this build). Portfolio "
                "hold/trim/exit review will activate once a BrokerConnector is added."
            ),
            holdings_reviewed=0,
        )
