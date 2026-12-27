import subprocess
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from testcontainers.community.postgres import PostgresContainer

from assistant.main import app

MIGRATIONS = Path(__file__).parent.parent / "migrations"


@pytest.fixture(scope="session")
def database_url():
    with PostgresContainer("postgres:18") as postgres:
        url = postgres.get_connection_url(driver=None) + "?sslmode=disable"
        subprocess.run(
            [
                "dbmate",
                "--url",
                url,
                "--migrations-dir",
                str(MIGRATIONS),
                "--no-dump-schema",
                "migrate",
            ],
            check=True,
        )
        yield url


@pytest.fixture
def client(database_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database_url)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db(database_url):
    with psycopg.connect(database_url) as conn:
        yield conn
