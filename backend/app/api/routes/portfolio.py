from fastapi import APIRouter

from app.agents.portfolio import PortfolioAgent, PortfolioReview

router = APIRouter()


@router.get("/portfolio/review", response_model=PortfolioReview)
def portfolio_review():
    return PortfolioAgent().review()
