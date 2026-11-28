"""Test configuration.

Integration tests need a reachable PostgreSQL (DB_HOST/DB_PORT/POSTGRES_* env
vars). Each session creates a fresh `loantrack_test` database so tests never
depend on, or modify, development data. Without a database, integration tests
are skipped and unit tests still run.
"""

import os
import time

import psycopg
import pytest
from psycopg import sql

TEST_DB = "loantrack_test"

os.environ.setdefault("POSTGRES_USER", "loantrack")
os.environ.setdefault("POSTGRES_PASSWORD", "change-me-local-only")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_RETRY_INITIAL_DELAY", "0.2")
os.environ.setdefault("DB_RETRY_MAX_DELAY", "1")


def _admin_conninfo(dbname: str = "postgres") -> str:
    return psycopg.conninfo.make_conninfo(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=dbname,
        connect_timeout=2,
    )


def _create_fresh_database(name: str) -> bool:
    try:
        with psycopg.connect(_admin_conninfo(), autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        return True
    except psycopg.OperationalError:
        return False


DB_AVAILABLE = _create_fresh_database(TEST_DB)
# Must be set before app.main is imported (it reads settings at import time).
os.environ["POSTGRES_DB"] = TEST_DB

requires_db = pytest.mark.skipif(not DB_AVAILABLE, reason="PostgreSQL not reachable")


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:  # runs the lifespan: starts the DB startup thread
        if DB_AVAILABLE:
            deadline = time.monotonic() + 15
            while c.get("/readyz").status_code != 200:
                if time.monotonic() > deadline:
                    pytest.fail("backend did not become ready within 15s")
                time.sleep(0.2)
        yield c


@pytest.fixture
def fresh_database():
    """Factory: create an empty database and return its conninfo."""

    def make(name: str) -> str:
        assert _create_fresh_database(name), "could not create database"
        return _admin_conninfo(name)

    return make
