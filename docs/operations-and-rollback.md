# Operations and Rollback Guide

## 1. Architecture and Deployment Overview

The **Rural Education Drive Management API** is a containerised FastAPI service backed by PostgreSQL:

- **API Layer (`app/api/`):** FastAPI application serving REST endpoints under `/api/v1` (`drives`, `registrations`) and `/health`, plus interactive OpenAPI/Swagger documentation at `/docs`.
- **Service & Repository Layer (`app/services/`, `app/repositories/`):** Implements education drive management, student identity resolution, and retry-safe registration using `Idempotency-Key` headers and SHA-256 request payload hashing.
- **Database Layer (`app/models/`, `app/core/database.py`, `alembic/`):** SQLAlchemy 2.0 ORM models (`education_drives`, `students`, `registrations`) with Alembic migrations (`alembic upgrade head`) executed at container startup before Uvicorn binds to the port.
- **Container & Hosting:** Built with a multi-stage `python:3.12-slim` `Dockerfile` (running as non-root `appuser`), tested via GitHub Actions CI (`.github/workflows/ci.yml`), and deployed on Render with a managed PostgreSQL database.

### Live Service Endpoints

- **Base URL:** https://rural-education-platform.onrender.com
- **Health Endpoint:** https://rural-education-platform.onrender.com/health
- **Swagger Documentation:** https://rural-education-platform.onrender.com/docs

---

## 2. Health and PostgreSQL Database Verification

The `GET /health` endpoint checks both application liveness and live PostgreSQL connectivity by executing a lightweight `SELECT 1` query through `app.core.database.check_database_connection()` (with a 10-second `connect_timeout` configured on the PostgreSQL engine).

- **Healthy response (`HTTP 200`):**

  ```json
  {
    "status": "ok",
    "service": "Rural Education Drive Management API",
    "environment": "production",
    "checks": {
      "database": "ok"
    }
  }
  ```

- **Unreachable database (`HTTP 503`):**

  ```json
  {
    "status": "unhealthy",
    "service": "Rural Education Drive Management API",
    "environment": "production",
    "checks": {
      "database": "error"
    }
  }
  ```

  Error responses intentionally omit connection strings, hostnames, and credentials.

Verify live health from the command line:

```bash
curl -i https://rural-education-platform.onrender.com/health
```

---

## 3. Inspecting Logs and CI Results

### Render Deployment and Runtime Logs

1. Open the Render Dashboard and select the `rural-education-platform` web service.
2. Open the **Events** tab to inspect deploy status, manual restarts, and failed builds.
3. Open the **Logs** tab to monitor:
   - Startup messages: `Running database migrations...`, Alembic revision output, and `Starting Uvicorn server...`.
   - Application JSON logs (`configure_logging` in `app/core/logging.py`), including startup/shutdown events, `GET /health` checks, and `Health check failed: database is unreachable` warnings if PostgreSQL drops.

### GitHub Actions CI Results

1. Open the repository on GitHub and select the **Actions** tab.
2. Inspect the **CI** workflow (`.github/workflows/ci.yml`), which triggers on `push` and `pull_request` for `main` and `master`.
3. Verify each step in the `ci` job (`ubuntu-latest`, Python `3.12`):
   - `ruff check .` (linting and import order)
   - `pytest -v` (API, validation, idempotency, concurrency, and health tests)
   - `docker/build-push-action` (`Dockerfile` build verification with `push: false`)

---

## 4. Environment Variables and Secrets Handling

Configuration is loaded via Pydantic Settings (`app/core/config.py`) from environment variables (and `.env` during local development). Never commit `.env` or paste real credentials into documentation, logs, or source files.

| Variable | Purpose | Production Notes |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL (normalized automatically to `postgresql+psycopg://`) | Stored as a secret in Render Environment; never committed |
| `APP_ENV` | Runtime environment identifier | Set to `production` on Render |
| `LOG_LEVEL` | Structured JSON log threshold | Default `INFO` |
| `DEBUG` | FastAPI debug flag | Keep `false` in production |
| `PORT` | HTTP listen port | Provided by Render (defaults to `10000` in `Dockerfile`, `8000` in `docker-compose.yml`) |

When rotating credentials:
1. Update `DATABASE_URL` (or `POSTGRES_PASSWORD` locally) in the Render Dashboard **Environment** settings.
2. Trigger a service restart or deploy so the running container picks up the updated environment.
3. Verify `https://rural-education-platform.onrender.com/health` returns `HTTP 200` with `"database": "ok"`.

---

## 5. Rollback Procedure

If a new deployment introduces an application regression or startup failure, roll back by reverting the faulty commit in Git rather than manually editing files on the server:

1. **Identify the faulty commit and previous known-good commit:**
   ```bash
   git log --oneline -n 10
   ```
2. **Create a clean revert commit (preserves Git history):**
   ```bash
   git revert <faulty-commit-sha>
   ```
   *(If multiple commits need to be rolled back, revert them from newest to oldest, or use `git revert --no-commit <bad-range>` followed by a single commit.)*
3. **Run local verification before pushing:**
   ```bash
   ruff check .
   pytest -v
   ```
4. **Push the revert to trigger CI and Render redeployment:**
   ```bash
   git push origin main
   ```
5. **Verify the rollback:**
   - Confirm the GitHub Actions CI run passes.
   - Monitor Render **Events** and **Logs** until the new deployment is marked **Live**.
   - Confirm `GET https://rural-education-platform.onrender.com/health` returns `HTTP 200` (`"status": "ok"`, `"database": "ok"`) and test core API routes via `/docs` or `curl`.

---

## 6. Database Migration Safety

The container startup command runs `alembic upgrade head` automatically before Uvicorn starts. Because database schema changes affect persistent data, follow these rules:

- **Do not run destructive downgrades casually in production:** Commands such as `alembic downgrade -1` or `alembic downgrade base` drop tables, columns, or constraints and permanently delete stored student and registration records.
- **Prefer forward-fix migrations:** If a schema change causes an issue in production, deploy a new forward migration (or application fix that stays backward-compatible with the existing schema) instead of dropping live tables.
- **Take a database backup/snapshot first** before running any schema modification that alters or removes existing columns or constraints.

---

## 7. Poor-Connectivity Retry Behaviour (`Idempotency-Key`)

Field volunteers in rural areas frequently experience unstable cellular networks and timeouts, causing clients to retry `POST /api/v1/drives/{drive_id}/registrations`.

- Clients must send a unique `Idempotency-Key` HTTP header per registration attempt.
- The API stores `idempotency_key` (unique constraint `uq_registrations_idempotency_key`) alongside a deterministic SHA-256 `request_hash` (`drive_id`, normalized `full_name`, `age`, `guardian_contact`).
- **Identical retry (same key + same payload):** Returns the original registration record without creating a duplicate row.
- **Key reuse with a different payload (same key + different student or drive):** Returns `HTTP 409 Conflict` to prevent accidental data corruption.
- **Duplicate student on the same drive (different key):** Enforced by `uq_registrations_drive_student` on `(drive_id, student_id)` and returns `HTTP 409 Conflict`.
- **Concurrent requests:** Handled via transaction rollbacks and constraint disambiguation so parallel retries cannot insert duplicate registrations.

---

## 8. Monitoring Limitations and Production Improvements

### Current Render Free Tier Limitations

- **No true zero-downtime guarantee:** On the Render Free tier, a single container instance handles traffic, restarts/cold starts interrupt active connections, and the instance may spin down after periods of inactivity (causing noticeable cold-start latency on the next request).
- **Basic monitoring only:** Current observability relies on Render's built-in `/health` HTTP polling, platform deploy logs, and stdout JSON logs. There is no external metrics store (Prometheus), error tracker (Sentry), uptime alerting (PagerDuty/Slack), or distributed tracing yet.

### Path to Higher Availability in Production

To support real-world multi-team field operations with minimal downtime:
1. Run **multiple application instances** behind a load balancer on a paid tier that keeps instances warm (`min_instances >= 2`).
2. Use **rolling or blue-green deployments** where new instances pass `/health` readiness checks before traffic shifts away from old instances, alongside backward-compatible expand-and-contract database migrations.
3. Add **external uptime monitoring, alerting, and centralized log/metric aggregation** so 5xx spikes or failed `/health` checks page operators immediately.
