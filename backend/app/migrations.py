"""Versioned SQL migration runner.

Applies db/migrations/NNN_name.sql files in numeric order, exactly once.

Concurrency safety: before touching the schema, the runner takes a PostgreSQL
*session-level advisory lock* with a fixed key. If three backend replicas start
at the same moment, one gets the lock and applies the pending migrations; the
others block until it releases the lock, then see that every version is
already recorded in schema_migrations and apply nothing. If the lock holder
crashes, PostgreSQL releases the lock automatically when its session ends.

Each migration and its schema_migrations row are committed in one transaction.
PostgreSQL DDL is transactional, so a failing migration leaves no partial state.
"""

import hashlib
import logging
import re
from pathlib import Path

import psycopg

log = logging.getLogger("loantrack.migrations")

# Arbitrary, fixed 64-bit key identifying "LoanTrack schema migrations".
MIGRATION_LOCK_KEY = 7_270_001

_FILENAME = re.compile(r"^(\d{3})_[a-z0-9_]+\.sql$")


class MigrationError(RuntimeError):
    pass


def discover(migrations_dir: Path) -> list[tuple[int, Path]]:
    """Return (version, path) pairs sorted by version; reject malformed sets."""
    if not migrations_dir.is_dir():
        raise MigrationError(f"Migrations directory not found: {migrations_dir}")
    found: dict[int, Path] = {}
    for path in migrations_dir.glob("*.sql"):
        match = _FILENAME.match(path.name)
        if not match:
            raise MigrationError(f"Bad migration filename (expected NNN_name.sql): {path.name}")
        version = int(match.group(1))
        if version in found:
            raise MigrationError(f"Duplicate migration version {version:03d}: {path.name}")
        found[version] = path
    return sorted(found.items())


def run_migrations(conn: psycopg.Connection, migrations_dir: Path) -> list[str]:
    """Apply pending migrations; return the filenames applied in this call."""
    migrations = discover(migrations_dir)
    conn.autocommit = True  # we control transactions explicitly below
    applied_now: list[str] = []

    log.info("Waiting for migration lock (key=%d)", MIGRATION_LOCK_KEY)
    conn.execute("SELECT pg_advisory_lock(%s)", (MIGRATION_LOCK_KEY,))
    log.info("Migration lock acquired")
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version     INTEGER     PRIMARY KEY,
                filename    TEXT        NOT NULL,
                checksum    TEXT        NOT NULL,
                applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        recorded = dict(conn.execute("SELECT version, checksum FROM schema_migrations").fetchall())

        for version, path in migrations:
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()

            if version in recorded:
                if recorded[version] != checksum:
                    raise MigrationError(
                        f"Migration {path.name} was modified after being applied "
                        "(checksum mismatch). Add a new migration instead."
                    )
                log.debug("Migration %s already applied, skipping", path.name)
                continue

            log.info("Applying migration %s", path.name)
            with conn.transaction():
                conn.execute(sql)  # multi-statement file; allowed without parameters
                conn.execute(
                    "INSERT INTO schema_migrations (version, filename, checksum) VALUES (%s, %s, %s)",
                    (version, path.name, checksum),
                )
            applied_now.append(path.name)

        if applied_now:
            log.info("Applied %d migration(s): %s", len(applied_now), ", ".join(applied_now))
        else:
            log.info("Schema up to date; no migrations to apply")
        return applied_now
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (MIGRATION_LOCK_KEY,))
        log.info("Migration lock released")


def main() -> None:
    """CLI entry point: `python -m app.migrations` (used to test concurrency)."""
    from app.config import Settings

    settings = Settings.from_env()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s [pid %(process)d] %(name)s: %(message)s",
    )
    with psycopg.connect(settings.conninfo()) as conn:
        run_migrations(conn, settings.migrations_dir)


if __name__ == "__main__":
    main()
