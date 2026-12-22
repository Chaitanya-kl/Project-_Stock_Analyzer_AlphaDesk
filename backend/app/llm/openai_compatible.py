"""Shared implementation for any LLM backend that speaks the OpenAI chat-completions
wire format (OpenRouter, NVIDIA build.nvidia.com, and others). A provider subclass is
just a base URL, an env var name for its error messages, and optional headers --
the structured-output strategy (JSON-mode + schema-in-prompt + one repair retry) is
identical across all of them, so it lives here once.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Optional, Type, TypeVar

from openai import OpenAI, RateLimitError
from pydantic import BaseModel, ValidationError

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)

# Free-tier keys (Gemini's free tier especially) often cap requests-per-minute in the
# low double digits. Rather than fail a whole analysis run the first time a call gets
# rate-limited, retry with backoff -- using the provider's own suggested delay when it
# gives one (e.g. Gemini's "retry in 49.5s"), else a conservative fixed wait.
MAX_RATE_LIMIT_RETRIES = 6
DEFAULT_RATE_LIMIT_BACKOFF_SECONDS = 20.0
_RETRY_DELAY_PATTERN = re.compile(r"retry.{0,20}?(\d+(?:\.\d+)?)s", re.IGNORECASE)


def _extract_retry_delay(error: RateLimitError) -> float:
    for source in (getattr(error, "body", None), str(error)):
        if not source:
            continue
        match = _RETRY_DELAY_PATTERN.search(str(source))
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
    return DEFAULT_RATE_LIMIT_BACKOFF_SECONDS


class LLMGenerationError(Exception):
    """Raised when the model's output can't be coerced into the requested schema
    even after one repair attempt. Callers should lower confidence / skip the idea,
    never fabricate a result."""


class OpenAICompatibleProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        key_env_var: str,
        default_headers: Optional[dict] = None,
    ):
        if not api_key:
            raise ValueError(f"{key_env_var} is required to use the {self.name} provider")
        self.model = model
        self._client = OpenAI(base_url=base_url, api_key=api_key, default_headers=default_headers)

    def _call(self, system_prompt: str, user_prompt: str) -> str:
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                )
                break
            except RateLimitError as exc:
                if attempt == MAX_RATE_LIMIT_RETRIES:
                    raise LLMGenerationError(
                        f"Model {self.model} stayed rate-limited after {MAX_RATE_LIMIT_RETRIES} retries: {exc}"
                    ) from exc
                delay = _extract_retry_delay(exc)
                logger.warning(
                    "Rate limited by %s (attempt %d/%d), waiting %.1fs before retrying",
                    self.name,
                    attempt + 1,
                    MAX_RATE_LIMIT_RETRIES,
                    delay,
                )
                time.sleep(delay)

        content = response.choices[0].message.content
        if not content:
            raise LLMGenerationError(f"Empty response from model {self.model}")
        return content

    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        schema = response_model.model_json_schema()
        full_system_prompt = (
            f"{system_prompt}\n\n"
            "You MUST respond with a single valid JSON object (no markdown fences, no "
            "commentary) matching exactly this JSON Schema:\n"
            f"{json.dumps(schema)}"
        )

        raw = self._call(full_system_prompt, user_prompt)

        try:
            data = json.loads(raw)
            return response_model(**data)
        except (json.JSONDecodeError, ValidationError) as first_error:
            repair_prompt = (
                f"{user_prompt}\n\n"
                "Your previous response failed validation with this error:\n"
                f"{first_error}\n\n"
                f"Previous response was:\n{raw}\n\n"
                "Return ONLY a corrected, valid JSON object matching the schema."
            )
            try:
                raw_retry = self._call(full_system_prompt, repair_prompt)
                data = json.loads(raw_retry)
                return response_model(**data)
            except (json.JSONDecodeError, ValidationError) as second_error:
                raise LLMGenerationError(
                    f"Model {self.model} failed to produce valid {response_model.__name__} "
                    f"after one repair attempt: {second_error}"
                ) from second_error
