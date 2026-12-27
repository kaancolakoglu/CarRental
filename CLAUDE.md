# CarRental

An AI assistant that handles customer chats for ACME Rent, a car rental
company. A case study with a 12-hour budget, built one thin slice at a time.

## Read before you plan

- `docs/intent.md`: what we build and why. Accepted, do not edit.
- `docs/spec.md`: exact behaviour. Section 12 is the definition of done.
- `DECISIONS.md`: why this and not that.
- `car-rental-case-study.md`: the assignment.

## How we work

In this repo these steps replace the global rule to show every edit in chat.

1. One slice at a time. Before any code, write `docs/plans/NN-name.md`: files,
   order, risks, and the tests that prove it. Then stop.
2. After the plan is approved, edit only what it names.
3. Run the checks, then report what changed, what you did not do, and what you
   are unsure about. Then stop.
4. Do not commit, push or add a dependency unless asked.
5. If the spec is silent or contradicts itself, ask. Do not guess.
6. A changed decision goes into `DECISIONS.md` in the same change.
7. When you make a suggestion and I decide not to use it, add an entry to
   `AGENT_LOG.md`: what you suggested, what I chose instead, and why.

## Commands

They exist from the first slice on.

- `docker compose up`
- `uv run pytest`
- `uv run ruff check .`
- `uv audit`

## Stack

Python, FastAPI, Pydantic AI (pinned), Postgres with plain SQL, pytest, uv. The
model is `claude-haiku-5-5`, set by an environment variable.

## Rules of the design

- The model has no tool that changes a reservation. Its tools only propose.
- Code decides identity, ownership, fees, and what counts as a yes.
- Reservations are never cached. Read the reservation system before every
  answer and every change.
- Customer text is masked before the model or a log sees it.
- Every tool call, API call and check writes a row to `steps`.

## Conventions

- Explicit over implicit. Simple over complex. Flat over nested.
- Write the smallest thing that makes the current slice work. No field,
  parameter or abstraction before the code that uses it. An abstraction needs a
  second caller.
- Fix the bug that exists, not one that might exist later.
- Errors never pass silently.
- No comments unless the code cannot say it.
- If the implementation is hard to explain, it is a bad idea.
- Look up every library API in its own docs before using it. Pydantic AI
  changes fast.
- Schema changes arrive as a new migration.
- Prefer `jq` and `yq` over scripts for JSON and YAML.

## Never

- Read or print `.env`. Secrets come from environment variables.
- Write your own crypto. Codes and tokens come from `secrets` and are compared
  with `hmac.compare_digest`.
- Silence a failing test or a scanner finding. Fix the cause.
