"""LoanTrack API."""

import logging
import socket
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from psycopg.rows import class_row
from psycopg_pool import PoolTimeout

from app.config import Settings
from app.db import Database, DatabaseNotReady
from app.models import Loan, LoanCreate

settings = Settings.from_env()
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("loantrack.api")

# Identifies which replica served a request (the pod name in Kubernetes).
HOSTNAME = socket.gethostname()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = Database(settings)
    db.start()  # non-blocking: the server accepts requests while the DB comes up
    app.state.db = db
    log.info("LoanTrack backend %s starting on %s", settings.app_version, HOSTNAME)
    yield
    db.close()


app = FastAPI(title="LoanTrack API", version=settings.app_version, lifespan=lifespan)


@app.middleware("http")
async def served_by_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Served-By"] = HOSTNAME
    response.headers["X-App-Version"] = settings.app_version
    return response


@app.exception_handler(DatabaseNotReady)
@app.exception_handler(PoolTimeout)
@app.exception_handler(OperationalError)
async def database_unavailable(request: Request, exc: Exception):
    log.warning("Database unavailable for %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "database unavailable"})


# --- Health -----------------------------------------------------------------
# These are plain `def` (not async): FastAPI runs them in a thread pool, so a
# blocking DB call never stalls the event loop.


@app.get("/healthz")
def healthz():
    """Liveness: the process is up and serving HTTP. Deliberately no DB call,
    so a database outage never causes Kubernetes to restart healthy pods."""
    return {"status": "ok", "version": settings.app_version, "served_by": HOSTNAME}


@app.get("/readyz")
def readyz(request: Request):
    """Readiness: the database is reachable via the pool."""
    ok, detail = request.app.state.db.check()
    body = {"status": "ready" if ok else "not ready", "database": detail, "served_by": HOSTNAME}
    return JSONResponse(status_code=200 if ok else 503, content=body)


# --- Loans ------------------------------------------------------------------

_LOAN_COLUMNS = "id, borrower_name, amount, interest_rate, term_months, created_at"


@app.get("/loans", response_model=list[Loan])
def list_loans(request: Request):
    with request.app.state.db.connection() as conn:
        with conn.cursor(row_factory=class_row(Loan)) as cur:
            cur.execute(f"SELECT {_LOAN_COLUMNS} FROM loans ORDER BY id")
            return cur.fetchall()


@app.post("/loans", response_model=Loan, status_code=201)
def create_loan(loan: LoanCreate, request: Request):
    with request.app.state.db.connection() as conn:
        with conn.cursor(row_factory=class_row(Loan)) as cur:
            cur.execute(
                f"""
                INSERT INTO loans (borrower_name, amount, interest_rate, term_months)
                VALUES (%(borrower_name)s, %(amount)s, %(interest_rate)s, %(term_months)s)
                RETURNING {_LOAN_COLUMNS}
                """,
                loan.model_dump(),
            )
            created = cur.fetchone()
    log.info("Created loan id=%s", created.id)
    return created
