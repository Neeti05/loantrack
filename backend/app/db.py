"""Database lifecycle: indefinite startup retry, migrations, connection pool.

Startup sequence (runs in a background thread so the HTTP server starts at once):

    waiting  --DB reachable-->  migrate  --ok-->  pool open  -->  ready
       ^  |                       |
       |  +-- connect fails ------+-- (any error) --> sleep(backoff) --+
       +---------------------------------------------------------------+

The loop never gives up: backoff doubles from retry_initial_delay up to
retry_max_delay (plus jitter, so many replicas don't retry in lockstep) and
keeps trying until PostgreSQL is available. /readyz reports 503 meanwhile.

After startup, the pool checks each connection before handing it out
(ConnectionPool.check_connection), so if PostgreSQL restarts, dead
connections are discarded and replaced rather than causing a backend restart.
"""

import logging
import random
import threading

import psycopg
from psycopg_pool import ConnectionPool

from app.config import Settings
from app.migrations import run_migrations

log = logging.getLogger("loantrack.db")


class DatabaseNotReady(RuntimeError):
    """Raised when a request needs the database before startup has finished."""


class Database:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._ready = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.pool = ConnectionPool(
            conninfo=settings.conninfo(),
            min_size=settings.pool_min,
            max_size=settings.pool_max,
            open=False,  # opened by the startup thread once the DB is reachable
            check=ConnectionPool.check_connection,
            timeout=5,  # max seconds a request waits for a free connection
            # How long one background reconnect attempt keeps retrying before the
            # pool gives up on it; later requests trigger fresh attempts, so a
            # longer outage still recovers (verified in M1 evidence 07).
            reconnect_timeout=settings.pool_reconnect_timeout,
            name="loantrack",
        )

    # --- lifecycle -------------------------------------------------------

    def start(self) -> None:
        self._thread = threading.Thread(target=self._startup_loop, name="db-startup", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self.pool.close()

    @property
    def startup_complete(self) -> bool:
        return self._ready.is_set()

    def _startup_loop(self) -> None:
        s = self._settings
        delay = s.retry_initial_delay
        attempt = 0
        while not self._stop.is_set():
            attempt += 1
            try:
                # A dedicated short-lived connection for migrations, separate
                # from the pool, so the advisory lock is held on one session.
                with psycopg.connect(s.conninfo()) as conn:
                    log.info("Connected to PostgreSQL at %s:%s (attempt %d)", s.db_host, s.db_port, attempt)
                    run_migrations(conn, s.migrations_dir)
                self.pool.open(wait=True, timeout=10)
                self._ready.set()
                log.info("Database startup complete; pool open (min=%d, max=%d)", s.pool_min, s.pool_max)
                return
            except Exception as exc:  # noqa: BLE001 - any failure means "retry later"
                sleep_for = delay + random.uniform(0, delay * 0.25)
                log.warning(
                    "Database not available (attempt %d): %s. Retrying in %.1fs",
                    attempt,
                    str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__,
                    sleep_for,
                )
                self._stop.wait(sleep_for)
                delay = min(delay * 2, s.retry_max_delay)

    # --- request-time helpers ----------------------------------------------

    def connection(self):
        """Borrow a pooled connection (context manager)."""
        if not self.startup_complete:
            raise DatabaseNotReady("database startup in progress")
        return self.pool.connection()

    def check(self) -> tuple[bool, str]:
        """Readiness check: can we run SELECT 1 right now?"""
        if not self.startup_complete:
            return False, "database startup in progress"
        try:
            with self.pool.connection(timeout=2) as conn:
                conn.execute("SELECT 1")
            return True, "ok"
        except Exception as exc:  # noqa: BLE001
            return False, f"database unreachable: {type(exc).__name__}"

    def stats(self) -> dict:
        return self.pool.get_stats()
