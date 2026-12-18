from sqlalchemy.ext.asyncio import AsyncSession


async def get_db() -> AsyncSession:
    raise RuntimeError("Database session provider is not configured")
