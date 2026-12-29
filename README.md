# Rural Education Drive Management API

Backend service for an NGO managing rural education drives, built with FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic, and Docker.

## Project Overview

The **Rural Education Drive Management API** supports managing rural education drives and registering students safely under unreliable network connectivity using `Idempotency-Key` headers, request payload hashing, database uniqueness constraints, and live database health checks.

### Implemented Endpoints

- `GET /health` — Application and PostgreSQL connectivity health check (`200` when healthy, `503` when database is unreachable).
- `POST /api/v1/drives` — Create an education drive.
- `GET /api/v1/drives` — List education drives.
- `GET /api/v1/drives/{drive_id}` — Retrieve an education drive by ID.
- `POST /api/v1/drives/{drive_id}/registrations` — Register a student for a drive (requires `Idempotency-Key` header; safe against identical retries and concurrent duplicates).
- `GET /api/v1/drives/{drive_id}/registrations` — List registrations for a drive.

## Technology Stack

- **Language:** Python 3.12
- **Web Framework:** FastAPI + Uvicorn
- **Database:** PostgreSQL 16
- **ORM & Migrations:** SQLAlchemy 2.0 + `psycopg` + Alembic
- **Validation & Config:** Pydantic v2 + Pydantic Settings
- **Testing & Linting:** pytest + HTTPX + Ruff
- **Containerisation:** Docker + Docker Compose

## Environment Configuration

Copy `.env.example` to `.env` and set a strong `POSTGRES_PASSWORD` before running locally or with Docker Compose:

```bash
cp .env.example .env
```

Key environment variables:

| Variable | Description | Default |
| --- | --- | --- |
| `APP_NAME` | Application display name | `Rural Education Drive Management API` |
| `APP_ENV` | Runtime environment (`development`, `staging`, `production`) | `development` |
| `DEBUG` | Enable FastAPI debug mode | `false` |
| `LOG_LEVEL` | Structured JSON log level | `INFO` |
| `API_V1_PREFIX` | Base prefix for versioned API routes | `/api/v1` |
| `APP_PORT` | Host port mapped to container port `8000` | `8000` |
| `POSTGRES_HOST` | PostgreSQL host (overridden to `db` inside Docker Compose) | `localhost` |
| `POSTGRES_PORT` | Host PostgreSQL port | `5432` |
| `POSTGRES_DB` | PostgreSQL database name | `rural_education_db` |
| `POSTGRES_USER` | PostgreSQL username | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL password (required in `.env`, never committed) | *(required)* |
| `DATABASE_URL` | Optional full SQLAlchemy URL override for local host runs | *(constructed from `POSTGRES_*`)* |

> Never commit `.env` or real database credentials to version control.

## Running with Docker Compose

The Compose stack runs three services on an internal `backend` bridge network:
- `db` (`postgres:16-alpine`) with a persistent named volume (`postgres_data`) and `pg_isready` health check.
- `migrate` (one-shot container) that waits for `db` to become healthy and runs `alembic upgrade head` once before the API starts.
- `api` (non-root Uvicorn container) that waits for `db` (`service_healthy`) and `migrate` (`service_completed_successfully`), and exposes `GET /health` with a container health check.

### Build and Start Containers

```bash
docker compose up -d --build
```

### Run Database Migrations

Migrations run automatically via the one-shot `migrate` service during `docker compose up`. To run or re-run migrations manually:

```bash
docker compose run --rm migrate
```

To check migration history or downgrade a revision:

```bash
docker compose run --rm migrate alembic current
docker compose run --rm migrate alembic downgrade -1
```

### Check Container Health

View container status and health checks (`healthy` / `Exited (0)` for `migrate`):

```bash
docker compose ps
```

Verify the API health endpoint directly:

```bash
curl http://localhost:8000/health
```

Expected response when PostgreSQL is reachable (`HTTP 200`):

```json
{
  "status": "ok",
  "service": "Rural Education Drive Management API",
  "environment": "development",
  "checks": {
    "database": "ok"
  }
}
```

### View Logs

Stream logs for all services or a specific service:

```bash
docker compose logs -f
docker compose logs -f api
docker compose logs -f migrate db
```

### Stop Containers

Stop and remove containers while **preserving** database data:

```bash
docker compose down
```

### Preserve Database Data Using the Volume

PostgreSQL data is stored in the named Docker volume `postgres_data` mounted at `/var/lib/postgresql/data`.
- `docker compose down` keeps `postgres_data` intact across restarts and rebuilds.
- Avoid `docker compose down -v` unless you intentionally want to delete the database volume and all stored records.
- Inspect the volume with `docker volume inspect rural-education-platform_postgres_data`.

## Local Setup (Without Docker)

1. Create and activate a Python 3.12 virtual environment:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```bash
   pip install -e ".[dev]"
   ```

3. Apply Alembic migrations against your PostgreSQL instance and start Uvicorn:

   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

## Running Tests and Checks

Run the automated test suite:

```bash
pytest -v
```

Run linting checks with Ruff:

```bash
ruff check .
```

Run Python bytecode compilation check:

```bash
python -m compileall app tests alembic
```
