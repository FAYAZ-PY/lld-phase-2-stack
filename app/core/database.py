from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    session_factory = getattr(
        request.app.state,
        "async_session_factory",
        None,
    )
    if session_factory is None:
        raise RuntimeError("Async database session factory is not configured")

    async with session_factory() as session:
        yield session
