from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app import main


class FakeProvider:
    async def generate_json(self, system_prompt: str, user_prompt: str) -> str:  # noqa: ARG002
        prompt = user_prompt.lower()
        if "proxima semana" in prompt or "próxima semana" in prompt:
            return json.dumps(
                {
                    "summary": "Hay una reunion para revisar el proyecto, pero faltan detalles de lugar y presentador.",
                    "entities": [{"name": "proxima semana", "type": "DATE"}],
                    "actions": ["decidir el lugar", "definir quien presentara"],
                    "confidence": 0.44,
                    "needs_clarification": True,
                    "clarifying_questions": [
                        "Que fecha exacta tendra la reunion?",
                        "En que lugar se realizara la reunion?",
                    ],
                }
            )

        return json.dumps(
            {
                "summary": "La Universidad organiza una reunion con fecha y responsable definidos, y se debe confirmar asistencia.",
                "entities": [
                    {"name": "La Universidad", "type": "ORG"},
                    {"name": "10 de abril de 2026", "type": "DATE"},
                    {"name": "Maria Lopez", "type": "PERSON"},
                ],
                "actions": ["confirmar asistencia antes del 5 de abril"],
                "confidence": 0.91,
                "needs_clarification": False,
                "clarifying_questions": [],
            }
        )


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(main, "build_provider", lambda _: FakeProvider())
    main._service = None
    with TestClient(main.app) as test_client:
        yield test_client
    main._service = None


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "llm_provider" in payload


def test_extract_clear_case(client: TestClient) -> None:
    response = client.post(
        "/extract",
        json={
            "text": "La Universidad organizara una reunion el 10 de abril de 2026 en el auditorio principal. Maria Lopez coordinara el evento y se solicitara confirmar asistencia antes del 5 de abril.",
            "domain": "universidad",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {
        "summary",
        "entities",
        "actions",
        "confidence",
        "needs_clarification",
        "clarifying_questions",
    }
    assert payload["needs_clarification"] is False
    assert payload["clarifying_questions"] == []
    assert 0 <= payload["confidence"] <= 1


def test_extract_ambiguous_case(client: TestClient) -> None:
    response = client.post(
        "/extract",
        json={
            "text": "Hay una reunion la proxima semana para revisar el proyecto. Necesitamos decidir el lugar y quien presentara.",
            "domain": "universidad",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["needs_clarification"] is True
    assert len(payload["clarifying_questions"]) >= 2


def test_extract_body_invalid_returns_422(client: TestClient) -> None:
    response = client.post("/extract", json={"foo": "bar"})
    assert response.status_code == 422


def test_extract_domain_missing_returns_422(client: TestClient) -> None:
    response = client.post("/extract", json={"text": "texto valido"})
    assert response.status_code == 422


def test_extract_domain_empty_returns_422(client: TestClient) -> None:
    response = client.post("/extract", json={"text": "texto valido", "domain": ""})
    assert response.status_code == 422


def test_extract_text_empty_returns_422(client: TestClient) -> None:
    response = client.post("/extract", json={"text": "", "domain": "universidad"})
    assert response.status_code == 422
