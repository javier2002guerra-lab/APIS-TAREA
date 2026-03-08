from __future__ import annotations

import logging
from typing import Any

from pydantic import ValidationError

from app.config import Settings
from app.exceptions import LLMInvocationError, ResponseContractError
from app.json_utils import parse_and_repair_json
from app.llm_provider import LLMProvider
from app.models import EntityType, ExtractRequest, ExtractResponse
from app.prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)


class ExtractionService:
    def __init__(self, settings: Settings, llm_provider: LLMProvider) -> None:
        self._settings = settings
        self._llm_provider = llm_provider

    async def extract(self, payload: ExtractRequest) -> ExtractResponse:
        attempts = self._settings.llm_max_retries + 1
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                raw_output = await self._llm_provider.generate_json(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=build_user_prompt(text=payload.text, domain=payload.domain),
                )
                parsed_output = parse_and_repair_json(raw_output)
                repaired_output = self._repair_contract(parsed_output, payload)
                return ExtractResponse.model_validate(repaired_output)
            except (LLMInvocationError, ValueError, ValidationError) as exc:
                last_error = exc
                logger.warning("Extraction attempt %s/%s failed: %s", attempt, attempts, exc)

        raise ResponseContractError(
            "Model output could not be validated against the response contract."
        ) from last_error

    def _repair_contract(self, data: dict[str, Any], payload: ExtractRequest) -> dict[str, Any]:
        summary = self._truncate_words(self._safe_str(data.get("summary")) or payload.text, 60)
        entities = self._normalize_entities(data.get("entities"))
        actions = self._normalize_string_list(data.get("actions"))
        confidence = self._clamp_confidence(data.get("confidence"))
        needs_clarification = self._coerce_bool(data.get("needs_clarification"))
        clarifying_questions = self._normalize_string_list(data.get("clarifying_questions"))

        if self._is_ambiguous_text(payload.text):
            needs_clarification = True

        if needs_clarification:
            while len(clarifying_questions) < 2:
                clarifying_questions.append(
                    self._default_question(index=len(clarifying_questions), domain=payload.domain)
                )
        else:
            clarifying_questions = []

        return {
            "summary": summary,
            "entities": entities,
            "actions": actions,
            "confidence": confidence,
            "needs_clarification": needs_clarification,
            "clarifying_questions": clarifying_questions,
        }

    @staticmethod
    def _normalize_entities(value: Any) -> list[dict[str, str]]:
        if not isinstance(value, list):
            return []

        entities: list[dict[str, str]] = []
        for item in value:
            if not isinstance(item, dict):
                continue

            name = ExtractionService._safe_str(item.get("name"))
            if not name:
                continue

            raw_type = ExtractionService._safe_str(item.get("type")).upper() or EntityType.OTHER.value
            entity_type = raw_type if raw_type in EntityType._value2member_map_ else EntityType.OTHER.value
            entities.append({"name": name, "type": entity_type})
        return entities

    @staticmethod
    def _normalize_string_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [item.strip() for item in value if isinstance(item, str) and item.strip()]

    @staticmethod
    def _clamp_confidence(value: Any) -> float:
        try:
            parsed = float(value)
        except Exception:  # noqa: BLE001
            parsed = 0.5
        return round(min(max(parsed, 0.0), 1.0), 3)

    @staticmethod
    def _coerce_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes"}
        if isinstance(value, (int, float)):
            return value > 0
        return False

    @staticmethod
    def _safe_str(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return str(value).strip()

    @staticmethod
    def _truncate_words(text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip(".,;:") + "..."

    @staticmethod
    def _is_ambiguous_text(text: str) -> bool:
        words = text.split()
        if len(words) < 12:
            return True
        if len(words) < 20 and "?" in text:
            return True
        return False

    @staticmethod
    def _default_question(index: int, domain: str) -> str:
        defaults = [
            f"What specific objective do you want to achieve in domain '{domain}'?",
            "What key details are missing (dates, owners, or constraints)?",
            "What exact action should be prioritized first?",
        ]
        if index < len(defaults):
            return defaults[index]
        return "Can you provide one additional concrete detail?"
