from __future__ import annotations

import pytest

from app.json_utils import parse_and_repair_json


def test_parse_and_repair_json_with_markdown_fences_and_trailing_commas() -> None:
    raw = """```json
    {
      "summary": "ok",
      "entities": [],
      "actions": [],
      "confidence": 0.8,
      "needs_clarification": false,
      "clarifying_questions": [],
    }
    ```"""
    parsed = parse_and_repair_json(raw)
    assert parsed["summary"] == "ok"
    assert parsed["needs_clarification"] is False


def test_parse_and_repair_json_with_python_like_dict() -> None:
    raw = "{'summary': 'ok', 'entities': [], 'actions': [], 'confidence': 0.3, 'needs_clarification': True, 'clarifying_questions': ['Q1','Q2']}"
    parsed = parse_and_repair_json(raw)
    assert parsed["needs_clarification"] is True
    assert len(parsed["clarifying_questions"]) == 2


def test_parse_and_repair_json_raises_for_non_json() -> None:
    with pytest.raises(ValueError):
        parse_and_repair_json("not a json payload")
