from collections.abc import AsyncGenerator
from uuid import UUID

from app.config import settings

engine = None
SessionLocal = None

if not settings.use_local_json:
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    engine = create_async_engine(settings.database_url, echo=False)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator:
    if settings.use_local_json:
        yield None
        return
    async with SessionLocal() as session:
        yield session


async def set_tenant_context(session, tenant_id: UUID) -> None:
    if settings.use_local_json or session is None:
        return
    from sqlalchemy import text

    await session.execute(
        text("SELECT set_config('app.tenant_id', :tid, true)"),
        {"tid": str(tenant_id)},
    )