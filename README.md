# Structured Extraction API

## Description
Microservice built with FastAPI that receives free text and returns a strictly validated JSON response.
The extraction uses an LLM provider (OpenAI by default), advanced prompting, response-contract enforcement, and output repair before final validation.

Main endpoint:
- `POST /extract`

Extra endpoint:
- `GET /health`

## Features
- FastAPI + `response_model` for strict output schema and OpenAPI docs.
- Pydantic request/response validation.
- Entity type validation with Enum:
  - `PERSON`, `ORG`, `DATE`, `LOCATION`, `OTHER`
- Confidence constrained to `[0, 1]`.
- Prompting with strict no-hallucination policy.
- Low-temperature LLM generation.
- JSON repair/normalization before response validation.
- Controlled HTTP errors when output cannot be validated.
- Provider layer decoupled for future LLM swaps.

## Prerequisites
- Python 3.11+
- `pip`
- OpenAI API key

## Installation
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Variables
Create `.env` from `.env.example`:

```bash
copy .env.example .env
```

Example `.env`:
```env
LOG_LEVEL=INFO
LLM_PROVIDER=openai
LLM_MAX_RETRIES=1
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4.1-mini
OPENAI_TEMPERATURE=0.1
OPENAI_TIMEOUT_SECONDS=30
```

Required:
- `OPENAI_API_KEY`

## Run the Project
```bash
uvicorn app.main:app --reload
```

API docs:
- `http://127.0.0.1:8000/docs`

## API Endpoints

### GET /health
Returns service and provider status.

Example:
```bash
curl -X GET "http://127.0.0.1:8000/health"
```

### POST /extract
Request body:
```json
{
  "text": "string",
  "domain": "string"
}
```

Contract response:
```json
{
  "summary": "string",
  "entities": [
    { "name": "string", "type": "PERSON" }
  ],
  "actions": ["string"],
  "confidence": 0.0,
  "needs_clarification": false,
  "clarifying_questions": []
}
```

## curl Examples

### 1) Clear input example
```bash
curl -X POST "http://127.0.0.1:8000/extract" ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"On 2026-03-02, Maria Lopez from Acme Corp requested to schedule a contract review in Guatemala City next Tuesday.\",\"domain\":\"legal\"}"
```

Possible response:
```json
{
  "summary": "On 2026-03-02, Maria Lopez from Acme Corp requested scheduling a contract review in Guatemala City for next Tuesday.",
  "entities": [
    { "name": "2026-03-02", "type": "DATE" },
    { "name": "Maria Lopez", "type": "PERSON" },
    { "name": "Acme Corp", "type": "ORG" },
    { "name": "Guatemala City", "type": "LOCATION" }
  ],
  "actions": ["schedule a contract review"],
  "confidence": 0.86,
  "needs_clarification": false,
  "clarifying_questions": []
}
```

### 2) Ambiguous input example
```bash
curl -X POST "http://127.0.0.1:8000/extract" ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"Need help with this issue soon.\",\"domain\":\"support\"}"
```

Possible response:
```json
{
  "summary": "Need help with this issue soon.",
  "entities": [],
  "actions": [],
  "confidence": 0.42,
  "needs_clarification": true,
  "clarifying_questions": [
    "What specific objective do you want to achieve in domain 'support'?",
    "What key details are missing (dates, owners, or constraints)?"
  ]
}
```

## Validation and Error Handling
- Request validation errors: FastAPI returns `422`.
- Missing LLM config (for example, missing `OPENAI_API_KEY`): `503`.
- Model output cannot be repaired/validated against contract: `502`.
- Unexpected server errors: `500`.

## Project Structure
```text
app/
  __init__.py
  config.py          # settings and environment config
  exceptions.py      # domain exceptions
  json_utils.py      # JSON parsing and repair helpers
  llm_provider.py    # provider abstraction + OpenAI implementation
  main.py            # FastAPI startup and routes
  models.py          # Pydantic request/response schemas
  prompts.py         # robust prompt templates
  service.py         # extraction business logic
.env.example
requirements.txt
README.md
```

## How Output Quality Is Enforced
1. LLM receives strict system prompt with explicit contract.
2. Response is parsed and repaired if needed (fences, wrappers, trailing commas, python-like dict).
3. Contract fields are normalized (types, enum values, defaults).
4. Final response is validated by Pydantic before returning.

## Video Demo Kit
This repository includes a ready-to-record demo kit:
- `video/guion_video.md`: narration script with timeline.
- `video/checklist_grabacion.md`: recording checklist.
- `video/make_demo_video.ps1`: generates the MP4 demo.
- `video/demo_api_extract.mp4`: generated base video.
- `video/sync_audio.ps1`: merges your narration audio into the MP4.
