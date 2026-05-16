"""OpenAI client: strict structured outputs, Pydantic validation, repair retries."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, TypeVar

import httpx
from openai import AsyncOpenAI, BadRequestError
from pydantic import BaseModel, ValidationError

from streaming_support.config import Settings
from streaming_support.llm.schema_utils import openai_strict_response_format
from streaming_support.logging_utils import log_event

LOG = logging.getLogger("streaming_support.llm")

TModel = TypeVar("TModel", bound=BaseModel)


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        timeout = httpx.Timeout(settings.llm_timeout_seconds)
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=timeout,
            max_retries=settings.llm_max_retries,
        )
        self._model = settings.openai_model

    async def complete_structured(
        self,
        *,
        system: str,
        user: str,
        output_model: type[TModel],
        schema_name: str,
        temperature: float = 0.0,
    ) -> TModel:
        """Return a validated Pydantic model using API JSON Schema when supported."""
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        response_format = openai_strict_response_format(model=output_model, name=schema_name)
        last_err: str | None = None

        for attempt in range(2):
            try:
                resp = await self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=temperature,
                    response_format=response_format,
                )
            except BadRequestError:
                if attempt > 0:
                    raise
                log_event(LOG, "llm_structured_format_fallback", model=self._model, schema_name=schema_name)
                resp = await self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )

            self._log_usage(resp)
            content = resp.choices[0].message.content or ""
            try:
                data = _extract_json_object(content)
                return output_model.model_validate(data)
            except (ValueError, ValidationError) as exc:
                last_err = str(exc)
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous reply did not match the required JSON schema. "
                            "Output one JSON object with the required fields only."
                        ),
                    }
                )

        raise ValueError(last_err or "structured output validation failed")


    def _log_usage(self, resp: Any) -> None:
        usage = getattr(resp, "usage", None)
        if usage is None:
            return
        log_event(
            LOG,
            "llm_token_usage",
            model=self._model,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            total_tokens=getattr(usage, "total_tokens", None),
        )


def _extract_json_object(text: str) -> dict[str, Any]:
    """Parse model text; regex fallback only when JSON mode still returns wrappers."""
    text = text.strip()
    try:
        val = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            raise ValueError("no json object found") from None
        val = json.loads(match.group(0))
    if not isinstance(val, dict):
        raise ValueError("json root must be object")
    return val
