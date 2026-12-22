from app.agents.devils_advocate import DevilsAdvocateAgent
from app.agents.schemas import DevilsAdvocateOutput
from tests.fake_llm import FakeLLMProvider


def test_devils_advocate_receives_full_draft():
    canned = DevilsAdvocateOutput(
        bear_case="Valuation is stretched relative to slowing growth.",
        counterpoints=["Strong balance sheet provides a cushion."],
        bear_case_convincing=False,
        recommended_action="keep",
    )
    fake_llm = FakeLLMProvider(canned)
    agent = DevilsAdvocateAgent(fake_llm)

    draft = {"symbol": "TCS", "thesis": "Steady compounder", "entry_low": 3500, "stop_loss": 3400}
    result = agent.challenge(draft)

    assert result.recommended_action == "keep"
    assert "TCS" in fake_llm.last_user_prompt
