from app.agents.portfolio import PortfolioAgent


def test_portfolio_agent_reports_not_connected():
    agent = PortfolioAgent()
    result = agent.review()

    assert result.broker_connected is False
    assert result.holdings_reviewed == 0
    assert "No broker is connected" in result.message
