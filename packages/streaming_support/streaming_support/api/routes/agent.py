"""POST /agent/respond."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.api.schemas import SupportTurnRequest, SupportTurnResponse
from streaming_support.db.session import get_session_factory
from streaming_support.orchestration.service import handle_agent_respond

router = APIRouter(prefix="/agent", tags=["agent"])


async def get_session() -> AsyncSession:
    factory = get_session_factory()
    async with factory() as session:
        yield session


@router.post("/respond", response_model=SupportTurnResponse)
async def respond(
    body: SupportTurnRequest,
    session: AsyncSession = Depends(get_session),
) -> SupportTurnResponse:
    return await handle_agent_respond(session, body)
