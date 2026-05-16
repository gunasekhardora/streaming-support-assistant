"""Off-topic and grounding behavior (no live OpenAI required)."""

import pytest
from httpx import ASGITransport, AsyncClient

from streaming_support.api.app import create_app
from streaming_support.api.routes import agent as agent_routes
from streaming_support.guardrails.grounding import OUT_OF_SCOPE_ANSWER
from test_support.fake_pg import FakeAsyncSession


@pytest.fixture()
def app_with_fake_db():
    async def _override_session():
        yield FakeAsyncSession()

    app = create_app()
    app.dependency_overrides[agent_routes.get_session] = _override_session
    yield app
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_capital_of_india_out_of_scope(app_with_fake_db) -> None:
    transport = ASGITransport(app=app_with_fake_db)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/agent/respond",
            json={
                "customer_id": 1,
                "conversation_id": "conv_geo",
                "message": "What is the capital of India?",
            },
        )
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] == "out_of_scope"
    assert body["selected_agent"] == "TriageAgent"
    assert body["tools_used"] == []
    assert "New Delhi" not in body["answer"]
    assert body["answer"] == OUT_OF_SCOPE_ANSWER
