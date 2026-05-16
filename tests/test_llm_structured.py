"""Unit tests for strict structured LLM helpers (no live API)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import BaseModel, ValidationError

from streaming_support.llm.client import LLMClient, _extract_json_object
from streaming_support.llm.schema_utils import openai_strict_response_format
from streaming_support.orchestration.triage import TriageLLMOutput


def test_openai_strict_response_format_has_required_fields() -> None:
    fmt = openai_strict_response_format(model=TriageLLMOutput, name="triage_result")
    assert fmt["type"] == "json_schema"
    assert fmt["json_schema"]["strict"] is True
    schema = fmt["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"intent", "selected_agent", "confidence", "reason"}
    assert "catalog_search" in schema["properties"]["intent"]["enum"]


def test_triage_llm_output_rejects_unknown_intent() -> None:
    with pytest.raises(ValidationError):
        TriageLLMOutput.model_validate(
            {
                "intent": "not_a_real_intent",
                "selected_agent": "KnowledgeAgent",
                "confidence": 0.5,
                "reason": "x",
            }
        )


def test_extract_json_object_from_fenced_text() -> None:
    data = _extract_json_object('Here:\n```json\n{"a": 1}\n```')
    assert data == {"a": 1}


@pytest.mark.asyncio
async def test_complete_structured_validates_with_pydantic(monkeypatch: pytest.MonkeyPatch) -> None:
    class MiniOut(BaseModel):
        label: str

    settings = MagicMock()
    settings.llm_timeout_seconds = 5.0
    settings.llm_max_retries = 0
    settings.openai_api_key = "sk-test"
    settings.openai_model = "gpt-4o-mini"

    client = LLMClient(settings)
    fake_resp = MagicMock()
    fake_resp.choices = [MagicMock(message=MagicMock(content='{"label": "ok"}'))]
    fake_resp.usage = None
    client._client.chat.completions.create = AsyncMock(return_value=fake_resp)

    out = await client.complete_structured(
        system="Return structured data only.",
        user="payload=1",
        output_model=MiniOut,
        schema_name="mini_out",
    )
    assert out.label == "ok"
    call_kwargs = client._client.chat.completions.create.await_args.kwargs
    assert call_kwargs["response_format"]["type"] == "json_schema"
    assert call_kwargs["temperature"] == 0.0
