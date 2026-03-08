from __future__ import annotations

from typing import Protocol

from app.config import LLMProviderName, Settings
from app.exceptions import LLMConfigurationError, LLMInvocationError


class LLMProvider(Protocol):
    async def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a JSON string from prompts."""


class OpenAIProvider:
    def __init__(self, settings: Settings) -> None:
        api_key_secret = settings.openai_api_key
        if api_key_secret is None or not api_key_secret.get_secret_value().strip():
            raise LLMConfigurationError("OPENAI_API_KEY is missing.")

        try:
            from openai import AsyncOpenAI
        except Exception as exc:  # noqa: BLE001
            raise LLMConfigurationError("OpenAI SDK is not available.") from exc

        self._client = AsyncOpenAI(
            api_key=api_key_secret.get_secret_value(),
            timeout=settings.openai_timeout_seconds,
        )
        self._model = settings.openai_model
        self._temperature = settings.openai_temperature

    async def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                temperature=self._temperature,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:  # noqa: BLE001
            raise LLMInvocationError("LLM request failed.") from exc

        content = response.choices[0].message.content
        if isinstance(content, str) and content.strip():
            return content
        raise LLMInvocationError("LLM returned empty content.")


def build_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == LLMProviderName.OPENAI:
        return OpenAIProvider(settings)
    raise LLMConfigurationError(f"Unsupported LLM provider: {settings.llm_provider}")
