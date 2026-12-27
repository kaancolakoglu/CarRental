FROM python:3.14-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /uvx /bin/

ENV UV_NO_DEV=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked

ENV PATH="/app/.venv/bin:$PATH"

COPY assistant ./assistant
COPY mock ./mock
COPY migrations ./migrations
