from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings

# API engine: a normal connection pool, shared across requests within the
# long-lived uvicorn event loop.
engine = create_async_engine(settings.database_url, pool_pre_ping=True)

async_session_factory = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False,
)

# Worker engine: Celery tasks run their async DB work under a fresh
# asyncio.run() event loop each time, and workers may be forked. Sharing a
# pooled connection across those boundaries corrupts the connection state, so
# workers use NullPool (connect/disconnect per use).
worker_engine = create_async_engine(
    settings.database_url, poolclass=NullPool, pool_pre_ping=True
)

worker_session_factory = async_sessionmaker(
    bind=worker_engine,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped async session."""
    async with async_session_factory() as session:
        yield session


@asynccontextmanager
async def worker_session() -> AsyncGenerator[AsyncSession, None]:
    """Async context manager yielding a session for use inside Celery tasks."""
    async with worker_session_factory() as session:
        yield session
