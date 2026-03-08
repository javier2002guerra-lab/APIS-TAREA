from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models import Entity, EntityType, ExtractRequest, ExtractResponse


def test_extract_request_requires_non_empty_fields() -> None:
    with pytest.raises(ValidationError):
        ExtractRequest(text="", domain="legal")

    with pytest.raises(ValidationError):
        ExtractRequest(text="valid text", domain="")


def test_extract_response_summary_must_be_at_most_60_words() -> None:
    summary = " ".join(f"word{i}" for i in range(61))
    with pytest.raises(ValidationError):
        ExtractResponse(
            summary=summary,
            entities=[],
            actions=[],
            confidence=0.5,
            needs_clarification=False,
            clarifying_questions=[],
        )


def test_extract_response_clarification_policy() -> None:
    with pytest.raises(ValidationError):
        ExtractResponse(
            summary="Valid summary",
            entities=[],
            actions=[],
            confidence=0.5,
            needs_clarification=True,
            clarifying_questions=["Only one question"],
        )

    with pytest.raises(ValidationError):
        ExtractResponse(
            summary="Valid summary",
            entities=[],
            actions=[],
            confidence=0.5,
            needs_clarification=False,
            clarifying_questions=["Should be empty"],
        )


def test_entity_type_enum_restricts_values() -> None:
    entity = Entity(name="Maria Lopez", type=EntityType.PERSON)
    assert entity.type == EntityType.PERSON

    with pytest.raises(ValidationError):
        Entity.model_validate({"name": "Acme", "type": "INVALID"})
