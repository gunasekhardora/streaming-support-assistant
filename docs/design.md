# Design — streaming support assistant (Pagila)

Operations (bootstrap, env vars, MCP Inspector): see [README](../README.md).  
Implementation checklist and test matrix: [implementation_plan.md](implementation_plan.md).

## Architecture (high level)

This service is a **single FastAPI process** with a **custom asyncio orchestration pipeline** rather than LangGraph or a similar graph runtime. The goal is **explicit control flow** that is easy to test, log, and explain: tier-1 policy → triage → specialist tools → grounding → tier-2 output review.

**Why custom orchestration:** The workflow is a shallow DAG with hard safety gates. A framework would add dependency and hiding without checkpointing or human-in-the-loop needs that justify it here.

```mermaid
flowchart TD
  HTTP[POST_agent_respond] --> T1[tier1_evaluate]
  T1 -->|block| Out[SupportTurnResponse]
  T1 -->|sensitive_mutation| HandoffEarly[HumanHandoffAgent_handoff_ticket]
  HandoffEarly --> Out
  T1 -->|allow| Tri[triage_route_mock_or_LLM]
  Tri -->|triage_error| KBFallback[KnowledgeAgent_fallback]
  KBFallback --> Disp
  Tri -->|out_of_scope| OOS[Fixed_refusal_TriageAgent]
  OOS --> Out
  Tri -->|in_scope| Disp[dispatch_specialist]
  Disp -->|tool_or_DB_error| SafeErr[safe_error_response]
  SafeErr --> Out
  Disp --> Ground[enforce_answer_grounding]
  Ground --> T2[tier2_review_and_repair]
  T2 --> Out
```

## API contract

**Request** (`SupportTurnRequest`): `customer_id` (optional), `conversation_id`, `message`.

**Response** (`SupportTurnResponse`) — same JSON shape on success, block, escalate, and error paths:

| Field | Purpose |
|-------|---------|
| `conversation_id` | Echoed correlation id (not conversational memory) |
| `intent` | Routing intent or policy intent (`blocked`, `sensitive_mutation`, etc.) |
| `selected_agent` | Specialist or `TriageAgent` for early exits |
| `reason` | Short routing rationale from triage or tier-1 policy |
| `answer` | Customer-facing text (from tools/KB/handoff templates only) |
| `confidence` | Triage confidence when applicable |
| `tools_used` | Tool names invoked this turn |
| `citations` | KB source URIs when applicable |
| `next_action` | e.g. `provide_customer_id`, `human_followup`, `retry`, `none` |
| `guardrail_result` | `tier1`, `tier1_code`, `tier2_status`, `tier2_notes` |

Models: `packages/streaming_support/streaming_support/api/schemas.py`.

## Module map

| Path | Role |
|------|------|
| `streaming_support/config.py` | `DATABASE_URL`, `OPENAI_*`, `MOCK_LLM` |
| `streaming_support/db/session.py` | Async engine + session factory (pooled in API) |
| `streaming_support/api/routes/agent.py` | `POST /agent/respond` |
| `streaming_support/orchestration/service.py` | Request lifecycle DAG |
| `streaming_support/orchestration/triage.py` | Mock/LLM triage + `normalize_triage()` |
| `streaming_support/agents/*` | One module per specialist; `dispatch.py` routes |
| `streaming_support/tools/*` | Typed tools + `tool_logging` + `mcp_metadata.py` |
| `streaming_support/guardrails/` | `tier1.py`, `tier2.py`, `grounding.py` |
| `streaming_support/llm/` | Structured OpenAI JSON for triage only |
| `streaming_support/mcp_app.py` | Stdio server `pagila-support-mcp` |
| `streaming_support/telemetry.py` | Optional OTLP spans |
| `test_support/fake_pg.py` | Fake `AsyncSession` for pytest and eval runner |
| `apps/api/`, `apps/pagila_support_mcp/` | HTTP and MCP entrypoints |
| `alembic/` | Migrations after Pagila restore |

## Request lifecycle (`handle_agent_respond`)

Implemented in `orchestration/service.py`:

1. `routing_start` log.
2. **Tier-1** (`tier1_evaluate`): prompt-injection block; sensitive subscription mutation → escalate to handoff ticket **before** triage; missing `customer_id` for account-specific questions → block.
3. **Triage** (`triage_route`): keyword rules when `MOCK_LLM=1` or no API key; else OpenAI structured JSON (`TriageLLMOutput`) validated with Pydantic. On triage exception → KB fallback. **`normalize_triage()`** enforces intent→agent map and low-confidence (`< 0.55`) fallback to `KnowledgeAgent` (except handoff / off-topic).
4. **`out_of_scope`**: fixed refusal, `TriageAgent`, no tools.
5. **Specialist** (`dispatch_specialist`): runs one agent module; templates `answer` from tool results (no LLM prose). DB/tool failures return a safe error response with partial `tools_used`.
6. **Grounding** (`enforce_answer_grounding`): KB must cite or use not-found wording; blocks long ungrounded answers without tools.
7. **Tier-2** (`tier2_review`, `repair_answer_if_malformed`): leakage phrases, empty-answer repair; `guardrail_review` log.
8. Return `SupportTurnResponse` (no server-side turn history).

Triage **`reason`** is returned on every response (and logged on `routing_triage`).

## Routing policy

| Intent | Agent | Tool(s) | Notes |
|--------|--------|---------|-------|
| `catalog_search` | CatalogAgent | `search_film_catalog` | Title, category, rating, rental rate, streaming flag |
| `subscription_question` | SubscriptionAgent | `get_customer_streaming_subscription` | Customer-scoped read |
| `rental_history` | RentalHistoryAgent | `get_customer_rental_history` | Recent rentals summary |
| `knowledge_question` | KnowledgeAgent | `search_kb` | Citations required when hits exist |
| `human_handoff` | HumanHandoffAgent | `create_handoff_ticket` | Simulated escalation |
| `out_of_scope` | TriageAgent | — | Fixed refusal; mock/LLM off-topic detection |
| `blocked` | TriageAgent | — | Tier-1 (e.g. prompt injection) |
| `missing_customer_context` | TriageAgent | — | Tier-1 when `customer_id` required |
| `sensitive_mutation` | HumanHandoffAgent | `create_handoff_ticket` | Tier-1 escalate; no DB mutation |

Unknown specialist name in dispatch defaults to `KnowledgeAgent`.

## Agents (seven roles)

| Role | Implementation |
|------|----------------|
| **TriageAgent** | `triage_route` + early exits (`TriageAgent` in JSON for block/OOS) |
| **CatalogAgent** | `agents/catalog.py` |
| **SubscriptionAgent** | `agents/subscription.py` |
| **RentalHistoryAgent** | `agents/rental.py` |
| **KnowledgeAgent** | `agents/knowledge.py` |
| **HumanHandoffAgent** | `agents/handoff.py` |
| **Guardrail review** | Tier-1 + grounding + tier-2 + repair (not a single LLM pass) |

**Answer composition:** Specialists format strings from typed tool outputs (example: `agents/catalog.py`). OpenAI is used **only** for triage routing JSON when `MOCK_LLM=0` and `OPENAI_API_KEY` is set.

## Database access

- **Baseline:** [Pagila](https://github.com/devrimgunduz/pagila) (`scripts/pagila_sql/`), restored before Alembic.
- **Migrations:** `film.streaming_available`; `streaming_subscription` with demo seed for `customer_id = 1`.
- **SQL:** Parameterized queries in tool modules; user message text is not concatenated into SQL.

**Deploy topology (summary):** `./demo` starts Docker Compose (Postgres + API), loads Pagila on empty volume, runs Alembic, seeds demo data. Details in [README](../README.md).

## Tool boundaries

| Tool | Backing | Ownership |
|------|---------|-----------|
| `search_film_catalog` | Postgres | Read-only catalog |
| `get_customer_streaming_subscription` | Postgres | Customer-scoped read |
| `get_customer_rental_history` | Postgres | Customer-scoped read |
| `search_kb` | Local JSON articles | Static KB |
| `create_handoff_ticket` | Mock | No account mutations |

Every tool call logs `conversation_id`, `tool_name`, `status`, `latency_ms`, and `error` when applicable (`tools/tool_logging.py`).

## MCP readiness

- **Metadata (all 5 tools):** `tools/mcp_metadata.py` — name, description, input/output JSON Schema, error behavior, auth note, ownership boundary.
- **Stdio server:** `pagila-support-mcp` exposes the **three** Postgres tools. KB and handoff stay API-only with full metadata in-process.
- **Engine lifecycle:** MCP creates a short-lived async engine per call; the API reuses a pooled engine (`db/session.py`).

Inspector and Cursor wiring: [README](../README.md).

## Guardrails

| Layer | When | Responsibility |
|-------|------|----------------|
| **Tier-1** | Before triage/tools | Injection block, sensitive mutation escalate, missing `customer_id` for account questions |
| **Grounding** | After specialist | Tool/KB-backed answers; KB not-found wording; suspicious ungrounded text |
| **Tier-2** | Before response | Forbidden phrase scan (system prompt, etc.); safe replacement answer |
| **Repair** | Before tier-2 | Empty/whitespace answer fallback |

The **Guardrail review** agent role maps to this combined pipeline, not tier-2 alone.

## Observability

Structured JSON log events (see `logging_utils.log_event`):

- `routing_start`, `routing_triage`, `routing_tier1_block`, `routing_out_of_scope`, `routing_complete`
- `tool_call` (per tool)
- `guardrail_review`, `specialist_error`, `triage_error`
- `llm_token_usage` (live triage only)

Optional: `pip install -e ".[otel]"` and `OTEL_EXPORTER_OTLP_ENDPOINT` for gRPC traces on `agent.respond`.

## Conversation state

**No multi-turn memory.** `conversation_id` is for logs and tool tracing only.

## Tradeoffs

| Choice | Rationale | Cost |
|--------|-----------|------|
| Custom asyncio DAG | Testable, explainable safety order | No built-in graph UI/checkpointing |
| Tool-templated answers | Truthful, eval-friendly | Less natural language variety |
| Mock triage in CI | Deterministic tests/evals | Keyword rules ≠ production routing |
| Live LLM triage only | Better edge routing | Possible mis-routes; answers still tool-grounded |
| MCP: 3 DB tools on stdio | Without exposing mock tools | KB/handoff not in Inspector |
| MCP per-call engine | Simple subprocess lifecycle | Extra connection overhead vs API pool |
| Sync HTTP API | Stable JSON contract per turn | No SSE streaming |

## Extension points

- Swap triage by implementing the same `TriageResult` contract (LangGraph, Agents SDK, etc.).
- Add an in-process `McpToolExecutor` adapter (not implemented).

## Non-goals

Production UI, real payments, real PII, heavy auth, perfect RAG, MCP for every tool, full deployment pipeline, conversational memory across turns.
