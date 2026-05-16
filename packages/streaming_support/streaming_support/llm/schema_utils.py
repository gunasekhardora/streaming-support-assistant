"""Convert Pydantic models to OpenAI strict JSON Schema response formats."""

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


def openai_strict_response_format(*, model: type[TModel], name: str) -> dict[str, Any]:
    """Build ``response_format`` for Chat Completions structured outputs (strict)."""
    schema = model.model_json_schema()
    _apply_strict_json_schema_rules(schema)
    return {
        "type": "json_schema",
        "json_schema": {
            "name": name,
            "strict": True,
            "schema": schema,
        },
    }


def _apply_strict_json_schema_rules(node: dict[str, Any]) -> None:
    """Recursively satisfy OpenAI strict JSON Schema constraints."""
    if "$defs" in node:
        for defn in node["$defs"].values():
            if isinstance(defn, dict):
                _apply_strict_json_schema_rules(defn)

    if node.get("type") == "object" and "properties" in node:
        node["additionalProperties"] = False
        node["required"] = list(node["properties"].keys())
        for prop in node["properties"].values():
            if isinstance(prop, dict):
                _apply_strict_json_schema_rules(prop)

    for key in ("items", "prefixItems"):
        child = node.get(key)
        if isinstance(child, dict):
            _apply_strict_json_schema_rules(child)
        elif isinstance(child, list):
            for item in child:
                if isinstance(item, dict):
                    _apply_strict_json_schema_rules(item)

    for combiner in ("anyOf", "allOf", "oneOf"):
        for variant in node.get(combiner, []):
            if isinstance(variant, dict):
                _apply_strict_json_schema_rules(variant)
