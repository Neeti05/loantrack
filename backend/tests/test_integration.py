"""Tests against a real PostgreSQL database."""

import threading
from decimal import Decimal

import psycopg

from app.config import Settings
from app.migrations import run_migrations
from tests.conftest import requires_db


@requires_db
def test_readyz_reports_database_ok(client):
    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json()["database"] == "ok"


@requires_db
def test_seed_data_present(client):
    loans = client.get("/loans").json()
    assert len(loans) >= 6
    assert {"Aarav Sharma", "Sneha Reddy"} <= {loan["borrower_name"] for loan in loans}


@requires_db
def test_create_loan_round_trip(client):
    body = {"borrower_name": "  Round Trip  ", "amount": "12345.67", "interest_rate": 7.25, "term_months": 18}
    r = client.post("/loans", json=body)
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["borrower_name"] == "Round Trip"  # whitespace stripped
    assert Decimal(created["amount"]) == Decimal("12345.67")  # no float rounding
    assert created["id"] in {loan["id"] for loan in client.get("/loans").json()}


@requires_db
def test_concurrent_migration_runners_apply_each_migration_once(fresh_database):
    conninfo = fresh_database("loantrack_race_test")
    migrations_dir = Settings.from_env().migrations_dir
    errors: list[Exception] = []
    start = threading.Barrier(3)  # release all three runners at the same instant

    def runner():
        try:
            with psycopg.connect(conninfo) as conn:
                start.wait()
                run_migrations(conn, migrations_dir)
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=runner) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert not errors
    with psycopg.connect(conninfo) as conn:
        versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version")]
        loan_count = conn.execute("SELECT count(*) FROM loans").fetchone()[0]
    assert versions == [1, 2]
    assert loan_count == 6  # seed applied once, not three times
