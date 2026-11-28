"""Tests that need no database."""

import pytest

from app.migrations import MigrationError, discover


def test_discover_orders_by_version(tmp_path):
    for name in ("010_c.sql", "002_b.sql", "001_a.sql"):
        (tmp_path / name).write_text("SELECT 1;")
    assert [p.name for _, p in discover(tmp_path)] == ["001_a.sql", "002_b.sql", "010_c.sql"]


@pytest.mark.parametrize("bad", ["1_short.sql", "001-dash.sql", "001_Upper.sql", "abc_x.sql"])
def test_discover_rejects_bad_filenames(tmp_path, bad):
    (tmp_path / bad).write_text("SELECT 1;")
    with pytest.raises(MigrationError, match="Bad migration filename"):
        discover(tmp_path)


def test_discover_rejects_duplicate_versions(tmp_path):
    (tmp_path / "001_a.sql").write_text("SELECT 1;")
    (tmp_path / "001_b.sql").write_text("SELECT 1;")
    with pytest.raises(MigrationError, match="Duplicate migration version"):
        discover(tmp_path)


def test_real_migrations_directory_is_valid():
    from app.config import Settings

    versions = [v for v, _ in discover(Settings.from_env().migrations_dir)]
    assert versions == sorted(versions) and versions[:2] == [1, 2]


def test_healthz_is_ok_without_touching_db(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert "X-Served-By" in r.headers


VALID = {"borrower_name": "Test User", "amount": "1000.00", "interest_rate": 9.5, "term_months": 12}


@pytest.mark.parametrize(
    "override",
    [
        {"amount": -1},
        {"amount": 0},
        {"amount": "10.555"},
        {"interest_rate": -0.01},
        {"interest_rate": 100.01},
        {"term_months": 0},
        {"term_months": 481},
        {"borrower_name": "   "},
        {"borrower_name": "x" * 101},
        {"id": 5},  # unknown/extra field
    ],
)
def test_post_loans_rejects_invalid_input(client, override):
    r = client.post("/loans", json={**VALID, **override})
    assert r.status_code == 422, r.text


@pytest.mark.parametrize("missing", ["borrower_name", "amount", "interest_rate", "term_months"])
def test_post_loans_rejects_missing_fields(client, missing):
    body = {k: v for k, v in VALID.items() if k != missing}
    assert client.post("/loans", json=body).status_code == 422
