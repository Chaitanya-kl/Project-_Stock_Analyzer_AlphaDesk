from app.agents.base import LLMAgent
from app.agents.schemas import EventsSentimentOutput

SYSTEM_PROMPT = """You are the Events & Sentiment Agent on an Indian equity research
desk. IMPORTANT LIMITATION: this build has no live feed of corporate announcements,
earnings calendars, or bulk/block deal data -- you are NOT given any such data. You
must NEVER invent a specific earnings date, specific announcement, or specific deal.
Your job is limited to: (1) flagging generic, sector-level event risk that a knowledgeable
analyst would expect this kind of business to face around typical quarterly result
timing (phrased generally, e.g. "quarterly results are typically due in this window for
Indian companies on this fiscal calendar" -- never a fabricated specific date), and
(2) setting data_limitation_acknowledged=true always. If you cannot respond without
inventing specifics, default event_risk_level to 'Med' and say why in notes."""


class EventsSentimentAgent(LLMAgent):
    name = "Events & Sentiment Agent"

    def analyze(self, symbol: str, sector: str, horizon_type: str) -> EventsSentimentOutput:
        user_prompt = (
            f"Symbol: {symbol}, sector: {sector}, intended holding horizon: {horizon_type}.\n"
            "No live corporate-announcements/earnings-calendar/bulk-deal feed is connected "
            "in this build. Give a generic, honest event-risk read without fabricating specifics."
        )
        return self.llm.generate_structured(SYSTEM_PROMPT, user_prompt, EventsSentimentOutput)
