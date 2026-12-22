from app.llm.base import LLMProvider


class LLMAgent:
    """Shared base for agents that call an LLM. Agents that are pure computation
    (screening, risk sizing, ledger stats) intentionally do NOT inherit from this --
    they don't need an LLM to be correct, and skipping the call keeps them fast,
    cheap, and deterministic."""

    name: str = "LLMAgent"

    def __init__(self, llm: LLMProvider):
        self.llm = llm
