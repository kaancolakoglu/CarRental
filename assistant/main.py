import logging
import os
import traceback
import uuid
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field

from assistant.steps import step

FIXED_REPLY = "Merhaba, ACME Rent asistanıyım. / Hello, I am the ACME Rent assistant."
NO_NUL = r"^[^\x00]*$"

logger = logging.getLogger("assistant")


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = AsyncConnectionPool(
        os.environ["DATABASE_URL"],
        min_size=1,
        max_size=4,
        open=False,
        check=AsyncConnectionPool.check_connection,
    )
    await pool.open(wait=True)
    app.state.pool = pool
    yield
    await pool.close()


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def trace(request: Request, call_next):
    trace_id = uuid.uuid4()
    request.state.trace_id = trace_id
    try:
        response = await call_next(request)
    # The outer edge of the app: a 500 must carry X-Trace-Id too. The message of
    # the exception is not logged, because it can quote customer text.
    except Exception as exc:  # noqa: BLE001
        error = exc
        while error:
            frames = "".join(traceback.format_tb(error.__traceback__))
            logger.error(
                "trace_id=%s error=%s\n%s", trace_id, type(error).__name__, frames
            )
            error = error.__cause__ or error.__context__
        response = JSONResponse({"detail": "Internal Server Error"}, status_code=500)
    response.headers["X-Trace-Id"] = str(trace_id)
    return response


class NewConversation(BaseModel):
    channel: Literal["web_chat", "whatsapp"]
    phone: str | None = Field(default=None, pattern=NO_NUL)


class NewMessage(BaseModel):
    text: str = Field(min_length=1, pattern=NO_NUL)


def fixed_reply() -> str:
    return FIXED_REPLY


@app.post("/conversations", status_code=201)
async def start_conversation(body: NewConversation, request: Request):
    async with request.app.state.pool.connection() as conn:
        cursor = await conn.execute(
            "insert into conversations (channel, phone) values (%s, %s)"
            " returning id, status",
            (body.channel, body.phone),
        )
        conversation_id, status = await cursor.fetchone()
    return {"id": conversation_id, "status": status}


@app.post("/conversations/{conversation_id}/messages")
async def send_message(conversation_id: UUID, body: NewMessage, request: Request):
    pool = request.app.state.pool
    trace_id = request.state.trace_id

    async with pool.connection() as conn:
        cursor = await conn.execute(
            "select status from conversations where id = %s", (conversation_id,)
        )
        conversation = await cursor.fetchone()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    async with step(pool, conversation_id, trace_id, "fixed_reply"):
        reply = fixed_reply()

    async with pool.connection() as conn:
        await conn.execute(
            "insert into messages (conversation_id, role, text)"
            " values (%s, 'customer', %s)",
            (conversation_id, body.text),
        )
        await conn.execute(
            "insert into messages (conversation_id, role, text)"
            " values (%s, 'assistant', %s)",
            (conversation_id, reply),
        )

    return {"reply": reply, "status": conversation[0], "trace_id": trace_id}


@app.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: UUID, request: Request):
    async with request.app.state.pool.connection() as conn:
        cursor = await conn.execute(
            "select channel, status from conversations where id = %s",
            (conversation_id,),
        )
        conversation = await cursor.fetchone()
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        cursor = await conn.execute(
            "select role, text, created_at from messages"
            " where conversation_id = %s order by id",
            (conversation_id,),
        )
        messages = await cursor.fetchall()

    channel, status = conversation
    return {
        "id": conversation_id,
        "channel": channel,
        "status": status,
        "messages": [
            {"role": role, "text": text, "created_at": created_at}
            for role, text, created_at in messages
        ],
    }
