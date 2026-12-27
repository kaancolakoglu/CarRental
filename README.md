# CarRental

An AI assistant that handles customer chats for ACME Rent.

## Run

    cp .env.example .env
    docker compose up

The assistant is on http://localhost:8000/docs, the mock on
http://localhost:8001/docs.

## Test

    uv run pytest

Docker has to be running. The tests start their own Postgres.
