from app.agents.base import LLMAgent
from app.agents.schemas import DevilsAdvocateOutput

SYSTEM_PROMPT = """You are the Devil's Advocate Agent on an Indian equity research
desk. You are given a drafted stock idea (thesis, fundamentals read, technical read,
entry/target/stop). Your sole job is to build the strongest honest bear case against
it using ONLY the facts you were given -- do not invent new facts, but you may draw
reasonable adverse inferences from the facts you have (e.g. a high valuation despite
slowing growth, a technical setup overly dependent on a continued uptrend, a sector
historically prone to multiple compression). Be genuinely adversarial, not a rubber
stamp -- if you cannot find a real weakness, say so honestly rather than inventing a
weak one. Set bear_case_convincing=true only if the bear case meaningfully threatens
the thesis; recommended_action must be 'keep' (bear case is weak/answered), 'downgrade'
(bear case raises real but not fatal concerns), or 'drop' (bear case defeats the thesis)."""


class DevilsAdvocateAgent(LLMAgent):
    name = "Devil's Advocate Agent"

    def challenge(self, idea_draft: dict) -> DevilsAdvocateOutput:
        user_prompt = f"Drafted idea to stress-test:\n{idea_draft}\n\nBuild the strongest honest bear case."
        return self.llm.generate_structured(SYSTEM_PROMPT, user_prompt, DevilsAdvocateOutput)
