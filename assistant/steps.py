import time
from contextlib import asynccontextmanager
from uuid import UUID

from psycopg_pool import AsyncConnectionPool


@asynccontextmanager
async def step(
    pool: AsyncConnectionPool, conversation_id: UUID, trace_id: UUID, name: str
):
    started = time.perf_counter()
    try:
        yield
    except Exception as exc:
        await _write(pool, conversation_id, trace_id, name, type(exc).__name__, started)
        raise
    await _write(pool, conversation_id, trace_id, name, None, started)


async def _write(
    pool: AsyncConnectionPool,
    conversation_id: UUID,
    trace_id: UUID,
    name: str,
    error: str | None,
    started: float,
) -> None:
    duration_ms = round((time.perf_counter() - started) * 1000)
    async with pool.connection() as conn:
        await conn.execute(
            "insert into steps (conversation_id, trace_id, name, ok, error, duration_ms)"
            " values (%s, %s, %s, %s, %s, %s)",
            (conversation_id, trace_id, name, error is None, error, duration_ms),
        )
