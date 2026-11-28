"""Application settings, read once from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path

# Repo layout: <root>/backend/app/config.py -> <root>/db/migrations
_DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "db" / "migrations"


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"Required environment variable {name} is not set")
    return value


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    pool_min: int
    pool_max: int
    pool_reconnect_timeout: float
    retry_initial_delay: float
    retry_max_delay: float
    migrations_dir: Path
    app_version: str
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            db_host=_env("DB_HOST", "localhost"),
            db_port=int(_env("DB_PORT", "5432")),
            db_name=_env("POSTGRES_DB"),
            db_user=_env("POSTGRES_USER"),
            db_password=_env("POSTGRES_PASSWORD"),
            pool_min=int(_env("DB_POOL_MIN", "1")),
            pool_max=int(_env("DB_POOL_MAX", "5")),
            pool_reconnect_timeout=float(_env("DB_POOL_RECONNECT_TIMEOUT", "300")),
            retry_initial_delay=float(_env("DB_RETRY_INITIAL_DELAY", "1")),
            retry_max_delay=float(_env("DB_RETRY_MAX_DELAY", "30")),
            migrations_dir=Path(_env("MIGRATIONS_DIR", str(_DEFAULT_MIGRATIONS_DIR))),
            app_version=_env("APP_VERSION", "dev"),
            log_level=_env("LOG_LEVEL", "info").upper(),
        )

    def conninfo(self) -> str:
        # Built as keyword/value pairs; psycopg escapes values itself when
        # passed via make_conninfo, so the password is never logged here.
        from psycopg.conninfo import make_conninfo

        return make_conninfo(
            host=self.db_host,
            port=self.db_port,
            dbname=self.db_name,
            user=self.db_user,
            password=self.db_password,
            connect_timeout=3,
            application_name="loantrack-backend",
        )
