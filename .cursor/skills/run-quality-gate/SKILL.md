---
name: run-quality-gate
description: Runs pytest, HTTP eval runner, and optional ruff for the streaming support assistant. Use when validating changes, before commit, when the user asks to run tests or evals, or after editing agents, tools, guardrails, or eval_cases.json.
---

# Run quality gate

Work from the **repository root** (this project’s root, where `pyproject.toml` lives).

## Prerequisites

- Editable install: `pip install -e ".[dev,mcp]"`
- `MOCK_LLM=1` in the environment (or `.env`) so tests do not require OpenAI.

## Steps

1. **Unit and contract tests**
   ```powershell
   .\.venv\Scripts\pytest -q
   ```
   On Unix: `python -m pytest -q`

2. **Eval suite (HTTP contract on `POST /agent/respond`)**
   ```powershell
   .\.venv\Scripts\python scripts\run_evals.py
   ```
   Must print `failures=0`. If you changed `evals/eval_cases.json`, update expectations or fix routing/tools/guardrails.

3. **Lint (optional)**
   ```powershell
   .\.venv\Scripts\ruff check packages apps tests scripts
   ```

## If something fails

- **Eval intent/agent/tools mismatch**: check `orchestration/triage.py` (mock path) and `agents/dispatch.py`.
- **Missing must-include terms**: check specialist answer text and `citations` in `agents/knowledge.py`.
- **Import errors**: reinstall editable package after new modules.

Do not skip evals when only triage or guardrail unit tests were run.
