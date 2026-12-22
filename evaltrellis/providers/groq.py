"""Groq's OpenAI-compatible endpoint, with separate generation and grading options."""

from typing import Any

from evaltrellis.providers.openai_provider import OpenAIProvider

BASE_URL = "https://api.groq.com/openai/v1"
GENERATOR = "qwen/qwen3.8-27b"
JUDGE = "openai/gpt-oss-120b"


class GroqProvider(OpenAIProvider):
    def __init__(self, api_key: str, *, for_judge: bool, **limits: Any) -> None:
        super().__init__(api_key, name="groq", base_url=BASE_URL, **limits)
        self._for_judge = for_judge

    def _options(self, model: str, max_tokens: int | None) -> dict[str, Any]:
        options: dict[str, Any] = {
            "max_completion_tokens": min(max_tokens or self._max_tokens, self._max_tokens),
            "temperature": 0,
            "reasoning_effort": "none" if model == GENERATOR else "low",
        }
        if self._for_judge:
            options["response_format"] = {"type": "json_object"}
        return options
