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

## Running with Docker Compose *(planned: M4)*

## Running on Kubernetes *(planned: M5/M6)*

## Operations demos *(planned: M7)*

## Troubleshooting *(planned)*

## Documentation

- [BRANCHING.md](BRANCHING.md): Git workflow and release process
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): architecture and design decisions
- EVIDENCE.md: command outputs and screenshots *(planned)*
- AI_USAGE.md: how AI assistance was used *(planned)*
