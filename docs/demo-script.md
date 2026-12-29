# 5-Minute Demo Script — Rural Education Drive Management API

**Target Duration:** 5:00  
**Live Links to Open Before Recording:**
- Swagger UI: https://rural-education-platform.onrender.com/docs
- Health Endpoint: https://rural-education-platform.onrender.com/health
- GitHub Repository (Actions CI tab) and Render Dashboard (Logs/Events)

---

## 0:00–0:40 — Problem Introduction

**On Screen:** Title slide or `README.md` in VS Code / GitHub.

**Narration:**
> "Hi everyone. For my internship capstone project, I built the **Rural Education Drive Management API**.
>
> NGOs running education drives in rural areas often register students in the field under poor or intermittent internet connectivity. When a mobile app times out and retries a request, a naive backend creates duplicate student registrations—skewing attendance counts and wasting limited drive capacity.
>
> My goal was to build a simple, containerised, production-ready FastAPI backend that stores education drives and registrations reliably in PostgreSQL and handles retries safely without creating duplicate data."

---

## 0:40–1:30 — Architecture: FastAPI, PostgreSQL, and Docker

**On Screen:** Project directory tree (`app/`, `alembic/`, `Dockerfile`, `docker-compose.yml`).

**Narration:**
> "Let's look quickly at the architecture.
>
> The application is built with Python 3.12 and FastAPI, organized into clean layers: API routes under `app/api/routes/`, Pydantic v2 schemas for input validation, a service and repository layer for business rules, and SQLAlchemy 2.0 models backed by PostgreSQL with Alembic migrations.
>
> To prevent duplicate data at the database level—not just in Python—the `registrations` table enforces two key constraints: a unique constraint on `(drive_id, student_id)` so a student cannot be registered twice for the same drive, and a unique constraint on `idempotency_key` paired with a SHA-256 hash of the request payload.
>
> Everything is packaged in a multi-stage `Dockerfile` running as a non-root user, with a `docker-compose.yml` setup for local PostgreSQL, migrations, and API testing."

---

## 1:30–2:30 — Creating and Retrieving an Education Drive

**On Screen:** Open Swagger UI (`https://rural-education-platform.onrender.com/docs`). Expand `POST /api/v1/drives` and `GET /api/v1/drives/{drive_id}`.

**Narration:**
> "Now let's test the live API deployed on Render.
>
> First, I'll create a new education drive using `POST /api/v1/drives`—giving it a title, location, start and end dates, and a capacity of 50 students. Clicking Execute returns `HTTP 201 Created` with the saved drive ID and timestamps.
>
> Next, I'll retrieve that drive using `GET /api/v1/drives/{drive_id}`—or list all drives with `GET /api/v1/drives`—confirming it returns `HTTP 200 OK` from our live PostgreSQL database. Invalid inputs, like an end date earlier than the start date or zero capacity, are automatically rejected with `422 Unprocessable Entity`."

---

## 2:30–3:45 — Student Registration, Idempotent Retry, and 409 Conflict

**On Screen:** Expand `POST /api/v1/drives/{drive_id}/registrations` in Swagger UI (or use a prepared terminal/HTTP client showing headers clearly).

**Narration:**
> "Next, let's demonstrate poor-connectivity retry safety on `POST /api/v1/drives/{drive_id}/registrations`.
>
> Notice the required `Idempotency-Key` header. I'll send a first registration for a student—say, `Asha Devi`, age 11—with `Idempotency-Key: demo-key-001`. We get `HTTP 201` back with the created registration ID and nested student record.
>
> Now imagine the field device lost signal before receiving that response and retries the exact same request with the exact same `Idempotency-Key: demo-key-001` and payload. When I execute it again, the API computes the same request hash, finds the existing record, and returns the **exact same registration ID** instead of inserting a duplicate.
>
> Finally, what if someone accidentally reuses `demo-key-001` with a *different* student payload? The SHA-256 request hash mismatches, and the API rejects it with `HTTP 409 Conflict`. And if I register the same student again using a *new* key, the database constraint on `(drive_id, student_id)` also blocks it with `409 Conflict`. Calling `GET /api/v1/drives/{drive_id}/registrations` confirms only one registration exists."

---

## 3:45–4:30 — Live Health Endpoint and Deployment

**On Screen:** Open `https://rural-education-platform.onrender.com/health` in a browser tab (or `curl`), then switch briefly to the Render Dashboard Logs/Events.

**Narration:**
> "Let's check the live health endpoint at `/health`.
>
> Unlike a static ping, `/health` executes a real `SELECT 1` query against PostgreSQL with a bounded 10-second connection timeout. Right now it returns `HTTP 200` with `"status": "ok"` and `"database": "ok"`. If PostgreSQL ever becomes unreachable, it returns `HTTP 503` with `"status": "unhealthy"` and `"database": "error"` without exposing any credentials or connection strings.
>
> In the Render Dashboard, we can see the container running `alembic upgrade head` on startup before launching Uvicorn, along with structured JSON logs."

---

## 4:30–5:00 — CI/CD, Rollback Strategy, and Retrospective

**On Screen:** GitHub Actions **CI** workflow run (`.github/workflows/ci.yml`) and `docs/operations-and-rollback.md`.

**Narration:**
> "To keep changes reliable, every push or pull request to `main` runs our GitHub Actions CI pipeline: Ruff lint checks, our 19-test pytest suite covering validation, idempotency, concurrency, and health checks, plus a Docker image build check.
>
> For rollback, if a deployment ever misbehaves, we revert the faulty commit in Git, push to trigger CI and Render redeployment, and verify `/health`—avoiding destructive Alembic downgrades against live data.
>
> Looking ahead, since this runs on Render's single-instance Free tier without true zero-downtime guarantees or external alerting, my next steps in production would be multi-instance rolling deployments, a staging environment, and Prometheus/alerting integration. Thank you for watching!"
