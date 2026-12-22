from app.agents.events_sentiment import EventsSentimentAgent
from app.agents.schemas import EventRiskLevel, EventsSentimentOutput
from tests.fake_llm import FakeLLMProvider


def test_events_agent_prompt_discloses_data_limitation():
    canned = EventsSentimentOutput(
        event_risk_level=EventRiskLevel.MEDIUM,
        notes=["No live announcements feed; generic quarterly-results timing risk only."],
        data_limitation_acknowledged=True,
    )
    fake_llm = FakeLLMProvider(canned)
    agent = EventsSentimentAgent(fake_llm)

    result = agent.analyze("TCS", "IT", "positional")

    assert result.data_limitation_acknowledged is True
    assert "No live corporate-announcements" in fake_llm.last_user_prompt
