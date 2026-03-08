from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException

from app.config import get_settings
from app.exceptions import LLMConfigurationError, ResponseContractError
from app.llm_provider import build_provider
from app.models import ExtractRequest, ExtractResponse
from app.service import ExtractionService

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version)
_service: ExtractionService | None = None


def get_extraction_service() -> ExtractionService:
    global _service
    if _service is None:
        provider = build_provider(settings)
        _service = ExtractionService(settings=settings, llm_provider=provider)
    return _service


@app.get("/health", tags=["system"])
async def health() -> dict[str, Any]:
    api_key_exists = (
        settings.openai_api_key is not None
        and bool(settings.openai_api_key.get_secret_value().strip())
    )
    return {
        "status": "ok",
        "version": settings.app_version,
        "llm_provider": settings.llm_provider.value,
        "llm_configured": api_key_exists,
    }


@app.post("/extract", response_model=ExtractResponse, tags=["extraction"])
async def extract(payload: ExtractRequest) -> ExtractResponse:
    try:
        service = get_extraction_service()
        return await service.extract(payload)
    except LLMConfigurationError as exc:
        logger.warning("LLM configuration error: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="LLM provider is not configured. Set OPENAI_API_KEY.",
        ) from exc
    except ResponseContractError as exc:
        logger.warning("Response contract validation error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Model output could not be validated against response contract.",
        ) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected extraction error: %s", exc)
        raise HTTPException(status_code=500, detail="Internal server error.") from exc
