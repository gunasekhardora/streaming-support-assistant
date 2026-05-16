---
name: add-db-tool-and-mcp
description: Adds a new Postgres-backed tool with Pydantic I/O, structured logging, MCP metadata, optional MCP stdio exposure, agent wiring, and eval coverage. Use when adding tools, extending MCP, or implementing new database-backed capabilities.
---

# Add a database-backed tool

## Checklist

1. **Implement tool** under `packages/streaming_support/streaming_support/tools/<name>.py`
   - Use `@with_tool_logging("<tool_name>")` from `tools/tool_logging.py`.
   - Accept `session: AsyncSession`, `conversation_id: str`, and typed params.
   - Use **parameterized** SQL only (`text(...)` + bind params). No string-built SQL from user input.

2. **Pydantic models** in `tools/mcp_metadata.py`
   - Add input/output models and append to `ALL_TOOL_SPECS` via `_spec(...)`.

3. **Export** from `tools/__init__.py`.

4. **Wire specialist** in `agents/<agent>.py` or `agents/dispatch.py` — keep one module per agent role.

5. **MCP server** (if exposing via stdio): register `@mcp.tool` in `streaming_support/mcp_app.py` (reuse tool function).

6. **Fake session** for tests/evals: extend `test_support/fake_pg.py` `FakeAsyncSession.execute` if the tool hits new SQL shapes.

7. **Tests**: add pytest for tool or HTTP path in `tests/`.

8. **Evals**: add or extend a row in `evals/eval_cases.json` with `expected_tools`, `must_include_terms`, etc.

9. **Run quality gate** — use the `run-quality-gate` skill (`pytest` + `scripts/run_evals.py`).

## Boundaries

- DB tools: read-only unless product explicitly requires writes (prefer handoff for mutations).
- Document `ownership_boundary` and `error_behavior` honestly in `ToolMcpSpec`.
