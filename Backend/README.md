# Lumina Data Backend

Enterprise AI Data Analyst platform backend. Production-ready FastAPI foundation built with clean architecture and multi-tenancy from day one.

## Tech Stack

- **Python 3.12**
- **FastAPI** — async web framework
- **LangGraph + LangChain** — agent orchestration
- **Supabase + PostgreSQL** — data store and auth
- **Pydantic v2** — validation & schemas
- **SQLAlchemy 2.0 (async)** — ORM
- **Uvicorn** — ASGI server
- **Docker + docker-compose** — containerization
- **Poetry** — dependency management

## Project Structure (Clean Architecture)

```
backend/
├── app/
│   ├── api/            # Routers, dependencies, error handlers
│   ├── core/           # Config, logging, exceptions, middleware, DI
│   ├── agents/         # LangGraph agent definitions
│   ├── tools/          # LangChain tool registry
│   ├── services/       # Business logic (orchestrates repositories)
│   ├── memory/         # Conversation memory adapters
│   ├── database/       # Supabase/Postgres clients, base ORM, sessions
│   ├── models/         # SQLAlchemy ORM models
│   ├── schemas/        # Pydantic v2 request/response DTOs
│   ├── repositories/   # Tenant-scoped data access layer
│   ├── auth/           # JWT, password hashing, dependencies
│   ├── utils/          # Shared helpers
│   └── main.py         # Application factory + ASGI entrypoint
├── tests/              # Pytest smoke tests
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

### Layer responsibilities

| Layer           | Owns                                                       | Knows about               |
|-----------------|------------------------------------------------------------|---------------------------|
| `api/routers`   | HTTP I/O, request/response mapping                         | schemas, services         |
| `services`      | Business logic, transaction boundaries                    | repositories, agents      |
| `repositories` | Tenant-scoped CRUD, query construction                    | models, database session  |
| `models`        | ORM mapping (SQLAlchemy)                                  | database                  |
| `schemas`       | Public API contract (Pydantic)                            | nothing                   |
| `agents/tools`  | LLM orchestration                                         | tools, memory             |

## Multi-Tenancy

Every multi-tenant ORM model carries an `organization_id` foreign key. The
`BaseRepository` automatically scopes every query by the caller's tenant,
which is extracted from the JWT at the dependency-injection boundary
(`app.auth.dependencies.Principal`) and propagated via contextvars for
log correlation.

## Getting Started

### Prerequisites

- Python 3.12+
- Poetry (`pipx install poetry`)
- Docker (for local Postgres/Supabase)

### Install

```bash
poetry install
cp .env.example .env   # then edit values
```

### Run locally

```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Run with Docker

```bash
docker-compose up --build
```

## API Surface

| Method | Path                                | Description                       |
|--------|-------------------------------------|-----------------------------------|
| GET    | `/health`                           | Liveness probe                   |
| GET    | `/version`                          | Build name & version              |
| POST   | `/auth/login`                       | Authenticate, receive tokens      |
| POST   | `/auth/register`                    | Create account                    |
| POST   | `/auth/refresh`                     | Refresh access token              |
| POST   | `/auth/logout`                      | Invalidate session                |
| GET    | `/organizations`                    | List tenants                      |
| POST   | `/organizations`                    | Create tenant                     |
| GET    | `/organizations/{org_id}`           | Fetch tenant                      |
| DELETE | `/organizations/{org_id}`           | Delete tenant                     |
| GET    | `/chat/sessions`                    | List chat sessions                |
| POST   | `/chat/sessions`                    | Create session                    |
| POST   | `/chat/sessions/{id}/messages`      | Send message to agent             |
| GET    | `/reports`                          | List reports                      |
| POST   | `/reports`                          | Create report                     |
| GET    | `/reports/{report_id}`              | Fetch report                       |
| GET    | `/files`                            | List files                        |
| POST   | `/files`                            | Upload file                       |
| GET    | `/files/{file_id}`                  | Fetch file metadata               |
| GET    | `/dashboard/summary`               | Aggregated metrics                |
| GET    | `/tools`                            | List agent tools                  |

Interactive docs at `/docs`, ReDoc at `/redoc`.

## Testing

```bash
poetry run pytest
```

## Status

Foundation only — placeholder routers, models, and agent scaffolding are in
place. Business logic implementations will land in subsequent milestones.
