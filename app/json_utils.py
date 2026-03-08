from __future__ import annotations

import ast
import json
import re
from typing import Any


def parse_and_repair_json(raw_text: str) -> dict[str, Any]:
    """
    Parse model output into a JSON dict.
    Applies lightweight repairs for common failures:
    - markdown fences
    - wrapper text around JSON
    - trailing commas
    - Python-like dict output (single quotes / True / False / None)
    """
    candidates = _build_candidates(raw_text)
    last_error: Exception | None = None

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except Exception as exc:  # noqa: BLE001
            last_error = exc

    for candidate in candidates:
        try:
            parsed = ast.literal_eval(candidate)
            if isinstance(parsed, dict):
                return parsed
        except Exception as exc:  # noqa: BLE001
            last_error = exc

    raise ValueError(f"Unable to parse model output as JSON object. Last error: {last_error}")


def _build_candidates(raw_text: str) -> list[str]:
    base = raw_text.strip()
    without_fences = _strip_code_fences(base)
    extracted = _extract_json_object(without_fences)
    cleaned = _remove_trailing_commas(extracted)

    candidates: list[str] = []
    for value in (base, without_fences, extracted, cleaned):
        if value and value not in candidates:
            candidates.append(value)
    return candidates


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_json_object(text: str) -> str:
    start = text.find("{")
    if start == -1:
        return text

    depth = 0
    end = -1
    for idx, char in enumerate(text[start:], start=start):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = idx
                break

    if end == -1:
        return text[start:]
    return text[start : end + 1]


def _remove_trailing_commas(text: str) -> str:
    return re.sub(r",(\s*[}\]])", r"\1", text)
