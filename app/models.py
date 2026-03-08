from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EntityType(str, Enum):
    PERSON = "PERSON"
    ORG = "ORG"
    DATE = "DATE"
    LOCATION = "LOCATION"
    OTHER = "OTHER"


class Entity(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, description="Entity text exactly as found in source.")
    type: EntityType = Field(..., description="Allowed entity type.")


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(..., min_length=1, description="Input text to analyze.")
    domain: str = Field(..., min_length=1, description="Business domain context.")


class ExtractResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(..., min_length=1, description="Short summary with max 60 words.")
    entities: list[Entity] = Field(default_factory=list, description="Structured entities.")
    actions: list[str] = Field(default_factory=list, description="Explicit suggested actions.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence from 0 to 1.")
    needs_clarification: bool = Field(..., description="True if missing key input data.")
    clarifying_questions: list[str] = Field(
        default_factory=list,
        description="Concrete follow-up questions when clarification is required.",
    )

    @field_validator("summary")
    @classmethod
    def validate_summary_word_count(cls, value: str) -> str:
        if len(value.split()) > 60:
            raise ValueError("summary must have at most 60 words.")
        return value

    @field_validator("actions", "clarifying_questions", mode="before")
    @classmethod
    def normalize_string_list(cls, value: object) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            return []
        return [item.strip() for item in value if isinstance(item, str) and item.strip()]

    @model_validator(mode="after")
    def validate_clarification_policy(self) -> "ExtractResponse":
        if self.needs_clarification and len(self.clarifying_questions) < 2:
            raise ValueError(
                "When needs_clarification=true, clarifying_questions must have at least 2 items."
            )
        if not self.needs_clarification and self.clarifying_questions:
            raise ValueError(
                "When needs_clarification=false, clarifying_questions must be empty."
            )
        return self
