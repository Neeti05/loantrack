# LoanTrack

A three-tier loan tracking application (static web UI → FastAPI → PostgreSQL),
packaged with Docker and deployed to Kubernetes (minikube) as an SRE/DevOps
take-home assignment.

> **Status:** under active development. Sections marked *(planned)* are filled
> in as each milestone is implemented and verified.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full diagram and
design decisions.

```
Browser → frontend (nginx, NodePort) → /api → backend (FastAPI, ClusterIP) → postgres (StatefulSet + PVC)
```

## API

| Method | Path       | Purpose                                  |
|--------|------------|------------------------------------------|
| GET    | `/loans`   | List loans                               |
| POST   | `/loans`   | Create a loan                            |
| GET    | `/healthz` | Liveness: process is running (no DB)     |
| GET    | `/readyz`  | Readiness: database is reachable         |

## Repository layout

```
backend/            FastAPI application
  app/              application code
  tests/            pytest suite
db/
  migrations/       versioned SQL migrations (001_*.sql, 002_*.sql, ...)
frontend/           static UI + nginx config template
k8s/                Kubernetes manifests
scripts/            deployment automation
docs/               architecture and evidence assets
```

## Prerequisites

- Docker with Compose v2
- minikube + kubectl (for Kubernetes)
- Python 3.10+ (only for running backend tests locally)

## Configuration

```bash
cp .env.example .env    # dummy values; .env is git-ignored
```

## Running the backend locally (development)

Needs a reachable PostgreSQL. A throwaway container on port 55432 works:

```bash
docker run -d --name lt-dev-pg -p 127.0.0.1:55432:5432 \
  -e POSTGRES_USER=loantrack -e POSTGRES_PASSWORD=change-me-local-only \
  -e POSTGRES_DB=loantrack postgres:16.16-alpine3.23

cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
export POSTGRES_USER=loantrack POSTGRES_PASSWORD=change-me-local-only \
       POSTGRES_DB=loantrack DB_HOST=localhost DB_PORT=55432
.venv/bin/uvicorn app.main:app --port 8000     # migrations run automatically
.venv/bin/python -m pytest -v                  # in another shell, same env vars
```

The backend can be started **before** PostgreSQL: it keeps retrying with
exponential backoff and becomes ready by itself (`/readyz` goes from 503 to
200). Verification output for M1 is in
[docs/evidence/m1-backend/](docs/evidence/m1-backend/README.md).

### Configuration reference

| Variable | Default | Purpose |
|----------|---------|---------|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | (required) | Database credentials |
| `DB_HOST` / `DB_PORT` | `localhost` / `5432` | Database address |
| `DB_POOL_MIN` / `DB_POOL_MAX` | `1` / `5` | Connection pool size per backend process |
| `DB_POOL_RECONNECT_TIMEOUT` | `300` | Seconds a background reconnect attempt retries before giving up (new requests start new attempts) |
| `DB_RETRY_INITIAL_DELAY` / `DB_RETRY_MAX_DELAY` | `1` / `30` | Startup backoff; retries indefinitely |
| `MIGRATIONS_DIR` | `<repo>/db/migrations` | Location of `NNN_name.sql` files |
| `APP_VERSION` | `dev` | Reported by `/healthz` and the `X-App-Version` header |
| `LOG_LEVEL` | `info` | Python log level |

## Running with Docker Compose *(planned: M4)*

## Running on Kubernetes *(planned: M5/M6)*

## Operations demos *(planned: M7)*

## Troubleshooting *(planned)*

## Documentation

- [BRANCHING.md](BRANCHING.md): Git workflow and release process
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): architecture and design decisions
- EVIDENCE.md: command outputs and screenshots *(planned)*
- AI_USAGE.md: how AI assistance was used *(planned)*
