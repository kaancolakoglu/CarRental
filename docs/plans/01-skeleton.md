# Plan 01: skeleton

Status: approved on 2026-12-27.

## Goal

`docker compose up` starts three containers, a customer can start a
conversation and get a fixed reply, and every response and step carries a trace
id. CI checks every push.

Spec section 12: no item passes yet. This slice is the ground they stand on. It
starts item 11 with a test that two conversations do not share history.

## Decided

1. **Conversation id: `uuid`, made by Postgres with `gen_random_uuid()`.**
   `GET /conversations/{id}` needs no API key (spec 2), so the id is the only
   thing that protects the history. It has 122 random bits.
   - Not chosen: `secrets.token_urlsafe(16)` as a text key.
2. **One message at a time per conversation (spec 2): not in this slice.** With
   a fixed reply there is nothing to put in order. The lock must not hold a
   database connection for the seconds a model call takes, and that choice
   belongs to the slice that adds the model call.
   - Not chosen: `SELECT ... FOR UPDATE` on the conversation row now.
3. **Postgres for the tests: `testcontainers` as a dev dependency.**
   `uv run pytest` stays one command and gets a clean database. It needs Docker
   running.
   - Not chosen: a `DATABASE_URL` and `docker compose up postgres` first.
4. **Postgres password: `.env.example` is committed, `docker-compose.yml` reads
   `${POSTGRES_PASSWORD:?}`.** Setup is `cp .env.example .env`, then
   `docker compose up`. The LLM key will need `.env` anyway.
   - Not chosen: a default password written in the compose file.

- **Migrations: dbmate, installed through `dbmate-bin`.** The assistant
  container runs `dbmate migrate` before uvicorn. The test fixture runs the
  same command. The app holds no migration code. Not our own runner; see
  `AGENT_LOG.md`.

## API in this slice

The spec gives the paths. These shapes are my proposal.

| Call | Body | Answer |
|---|---|---|
| `POST /conversations` | `{"channel": "web_chat" \| "whatsapp", "phone": optional}` | 201 `{"id", "status": "open"}` |
| `POST /conversations/{id}/messages` | `{"text"}`, at least 1 character | 200 `{"reply", "status", "trace_id"}` |
| `GET /conversations/{id}` | | 200 `{"id", "channel", "status", "messages": [{"role", "text", "created_at"}]}` |

- `role` is `customer` or `assistant`.
- Unknown id: 404. Bad body: 422.
- `GET` does not return `phone`.
- Fixed reply: "Merhaba, ACME Rent asistanıyım. / Hello, I am the ACME Rent
  assistant."

## Files, in order

1. `.gitignore`: `.env`, `.venv`, caches.
2. `.python-version`: 3.14.
3. `pyproject.toml`, `uv.lock`.
   - No `[build-system]`, so uv installs only the dependencies.
   - Runtime: `fastapi`, `uvicorn`, `psycopg[binary,pool]`, `dbmate-bin`.
   - Dev group: `pytest`, `httpx2` (FastAPI's `TestClient` needs it), `ruff`,
     `testcontainers[postgres]`.
   - `[tool.pytest.ini_options] pythonpath = ["."]`. Ruff keeps its defaults.
   - No Pydantic AI yet. Nothing calls it.
4. `migrations/001_init.sql`, with `-- migrate:up` and an empty
   `-- migrate:down`.
   - `conversations`: `id`, `channel`, `phone`, `status` default `open`,
     `created_at`. Checks on `channel` and `status`.
   - `messages`: `id`, `conversation_id`, `role`, `text`, `created_at`.
   - `steps`: `id`, `conversation_id`, `trace_id`, `name`, `ok`, `error`,
     `duration_ms`, `created_at`.
   - Not yet: `action_id` and the token columns. Each arrives by migration with
     the code that writes it.
5. `assistant/steps.py`: `step(pool, conversation_id, trace_id, name)`, an
   async context manager. It times the block and writes one row on exit, on its
   own connection, so the row survives a rollback. On an exception it writes
   `ok = false` and raises again.
6. `assistant/main.py`.
   - Lifespan: open the `AsyncConnectionPool` (`open=False`), close it.
   - Middleware: make a `trace_id`, run the request, set `X-Trace-Id`. On an
     unhandled exception it logs and answers 500 with the header, because spec
     10 says every response.
   - The three routes. A message does: look up the conversation, run the
     `fixed_reply` step, store both messages in one transaction.
7. `mock/main.py`: an empty FastAPI app. The contract arrives with lookup.
8. `Dockerfile`, `.dockerignore`: one image for `assistant` and `mock`.
   `python:3.14-slim-trixie`, uv 0.12.5 copied in, `uv sync --locked` without
   dev dependencies.
9. `docker-compose.yml`, `.env.example`.
   - `postgres:18` with a `pg_isready` healthcheck and a volume at
     `/var/lib/postgresql`.
   - `assistant` on port 8000, starts after postgres is healthy. Its command
     runs `dbmate migrate`, then uvicorn. dbmate is set by three variables:
     `DATABASE_URL`, `DBMATE_MIGRATIONS_DIR=./migrations` and
     `DBMATE_NO_DUMP_SCHEMA=true`.
   - `DATABASE_URL` ends in `?sslmode=disable`. dbmate and psycopg read the
     same one.
   - `mock` on port 8001.
10. `tests/conftest.py`: one Postgres container per test run, `dbmate migrate`
    against it with `subprocess.run(..., check=True)`, then one `TestClient`
    inside `with`, so the lifespan runs.
11. `tests/test_conversations.py`, `tests/test_trace.py`.
12. `.github/workflows/ci.yml`, on push and pull request.
    - Job 1: `actions/checkout@v7`, `astral-sh/setup-uv@v10.4.2` (there is no
      `v10` tag) with uv 0.12.5,
      `uv python install`, `uv sync --locked`, `uv run ruff check .`,
      `uv run pytest`, `uv audit --locked`.
    - Job 2: checkout with `fetch-depth: 0`, `gitleaks/gitleaks-action@v3`.
13. `README.md`: how to start and how to run the tests. Six lines.
14. `DECISIONS.md`, decision 11: psycopg 3 with an async pool, dbmate through
    `dbmate-bin`, testcontainers, Python 3.14, Postgres 18. Rejected for
    migrations: our own runner, yoyo, Alembic.

## Tests

- Start a conversation on each channel: 201, an id, status `open`. An unknown
  channel: 422.
- Send a message: the fixed reply, status `open`, and `trace_id` equals the
  `X-Trace-Id` header.
- Get a conversation: both messages, in order, with the status.
- Unknown id on send and on get: 404.
- 201, 404, 422 and 500 all carry `X-Trace-Id`. Two requests get two ids.
- One message writes one `steps` row: the conversation, the trace id from the
  header, name `fixed_reply`, `ok = true`, a duration.
- The reply step raises: the answer is 500 with the header, the row has
  `ok = false` and the error, and the exception's message is in neither the row
  nor the log.
- Two conversations: a message sent to one is not in the other's history.
- No test of dbmate itself. Every test runs on a schema that dbmate built, so
  a broken migration fails the whole run.
- By hand, in the report: `docker compose up`, then the three calls with
  `curl`.

## Risks

- **dbmate.** Tried against Postgres 18: `001_init.sql` as a name works, an
  empty down section works, a broken file leaves nothing behind and exits 2.
  - It refuses to connect without `?sslmode=disable`.
  - `dbmate-bin` is a third-party wheel, one version behind (2.38.2). Its
    binary has the same SHA-256 as dbmate's own release on macOS arm64, Linux
    amd64 and Linux arm64. `uv.lock` pins the wheel's hash.
  - `uv audit` sees the wheel's name, not what is inside the binary.
  - Not tried: a URL that starts with `postgresql://`, which is what
    testcontainers returns. I tried `postgres://`. I check this first.
- **testcontainers.** Tried: `testcontainers.community.postgres` with
  `get_connection_url(driver=None)` starts Postgres 18 here.
- **No masking yet (spec 8).** Until it exists, a log line and `steps.error`
  hold the exception's class name and stack frames, never its message. A
  Postgres error message can quote a row. Debugging is harder until then.
- **The access log shows the conversation id** in the path. See decision 1.
- **Two connections.** `step` takes its own connection. It never does so while
  the request holds another one, or a full pool would wait on itself.
- **A 500 from the middleware** is our own JSON, not FastAPI's.
- **Postgres 18** keeps its data at `/var/lib/postgresql`, not `.../data`.
  Postgres 19.0 is three months old, so 18.
- **Action versions** are tags, not commit hashes.
- **gitleaks** is free for a personal account. An organisation needs a licence
  key. Its maintainer ships security fixes only.
- **`uv audit`** exits 1 on a finding. It needs the network.

The spec leaves open, and this slice does not decide:

- WhatsApp without a `phone`. Accepted for now.
- A maximum length for `text`. None for now.
- The format of `phone`. Stored as sent.

## Not in this slice

- The model, Pydantic AI, tools, masking.
- The mock's contract, API key and switches. The assistant does not call the
  mock yet.
- `GET /conversations/{id}/steps` and the other four routes that need an API
  key. Tests read `steps` with SQL.
- `action_id`, tokens, `waiting` and `with_agent`.
- One message at a time. See decision 2.
- A compose smoke test in CI.
- dbmate's `--migration-lock`. One assistant runs.
