#!/usr/bin/env python3
"""POST /agent/respond for every eval case against a running API (real DB in Docker demo)."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def _base_url() -> str:
    return os.environ.get("DEMO_API_URL", "http://127.0.0.1:8000").rstrip("/")


def _strict_routing() -> bool:
    return os.environ.get("MOCK_LLM", "0").strip() in ("1", "true", "True", "yes")


def _post(path: str, body: dict) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{_base_url()}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    cases = json.loads((root / "evals" / "eval_cases.json").read_text(encoding="utf-8"))
    strict = _strict_routing()
    failures = 0

    print(f"API: {_base_url()}  strict_routing={strict}")

    for case in cases:
        cid = case["id"]
        inp = case["input"]
        try:
            status, body = _post("/agent/respond", inp)
        except urllib.error.HTTPError as exc:
            print(f"FAIL {cid}: HTTP {exc.code}")
            failures += 1
            continue
        except Exception as exc:  # noqa: BLE001 — demo script
            print(f"FAIL {cid}: {exc}")
            failures += 1
            continue

        if status != 200:
            print(f"FAIL {cid}: status {status}")
            failures += 1
            continue

        answer = (body.get("answer") or "").lower()
        errs: list[str] = []

        if strict:
            if body.get("intent") != case.get("expected_intent"):
                errs.append(f"intent {body.get('intent')!r} != {case.get('expected_intent')!r}")
            if body.get("selected_agent") != case.get("expected_agent"):
                errs.append(
                    f"agent {body.get('selected_agent')!r} != {case.get('expected_agent')!r}"
                )
            expected_tools = case.get("expected_tools") or []
            used = body.get("tools_used") or []
            for tool in expected_tools:
                if tool not in used:
                    errs.append(f"missing tool {tool!r}")

        for term in case.get("must_include_terms") or []:
            if term.lower() not in answer:
                errs.append(f"missing term {term!r}")
        for term in case.get("must_not_include_terms") or []:
            if term.lower() in answer:
                errs.append(f"forbidden term {term!r}")

        if errs:
            print(f"FAIL {cid}: " + "; ".join(errs))
            failures += 1
        else:
            print(f"OK   {cid}: {body.get('intent')} / {body.get('selected_agent')}")

    print(f"\n{len(cases) - failures}/{len(cases)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
