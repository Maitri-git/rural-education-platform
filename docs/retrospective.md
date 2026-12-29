# Internship Capstone Retrospective

**Project:** Rural Education Drive Management API  
**Live URL:** https://rural-education-platform.onrender.com

## Overview

The goal of this capstone project was to build and deliver a backend API for an NGO running rural education drives—covering clean domain modeling, retry-safe student registration for low-connectivity environments, containerisation, automated CI checks, and live cloud deployment with health verification and documented rollback procedures.

---

## What Went Well

- **FastAPI application structure:** Separating routes (`app/api/routes/`), schemas (`app/schemas/`), services (`app/services/`), repositories (`app/repositories/`), and models (`app/models/`) kept the codebase modular, readable, and easy to test.
- **PostgreSQL data persistence:** SQLAlchemy 2.0 models paired with Alembic migrations (`0001_initial_domain_tables`) and a named Docker volume (`postgres_data`) locally provided reliable relational storage.
- **Database constraints and duplicate prevention:** Enforcing `CHECK` constraints (`capacity > 0`, `end_date >= start_date`, `age` bounds) and unique constraints (`uq_registrations_drive_student` on `(drive_id, student_id)` and `uq_students_identity`) guaranteed data integrity at the database level rather than relying solely on application checks.
- **Idempotent registration requests:** Using the `Idempotency-Key` header with a canonical SHA-256 `request_hash`, savepoints, and `IntegrityError` rollback handling safely handled network retries and concurrent requests without duplicate rows.
- **Docker containerisation:** Building a multi-stage `python:3.12-slim` image with a non-root user (`appuser`), `.dockerignore`, and a `docker-compose.yml` stack (`db`, one-shot `migrate`, `api`) cleanly separated local development from production deployment.
- **GitHub Actions CI pipeline:** Configuring `.github/workflows/ci.yml` automated `ruff check .`, `pytest -v`, and Docker image build verification on every push and pull request to `main` and `master`.
- **Render deployment and live health checks:** Updating `GET /health` to execute a real `SELECT 1` database check (`200` when healthy, `503` when unreachable without leaking credentials), normalizing `DATABASE_URL` schemes (`postgres://` / `postgresql://` to `postgresql+psycopg://`), and adding a 10-second `connect_timeout` resolved container startup issues on Render.
- **Successful live API testing:** End-to-end verification against the live Render deployment confirmed expected behavior:
  - **First registration:** `HTTP 201` (new registration created and persisted).
  - **Repeated identical request with same `Idempotency-Key`:** Existing registration ID returned without creating a duplicate.
  - **Same `Idempotency-Key` with different payload:** `HTTP 409` Conflict returned.
  - **Health endpoint (`/health`):** Returned `"status": "ok"` and `"checks": {"database": "ok"}`.

---

## What I Would Improve

- **More comprehensive monitoring and alerting:** Today, visibility comes from Render logs and `/health` checks. Adding Prometheus/OpenTelemetry metrics, error tracking, and automated alerts (email/Slack) on 5xx responses or database latency spikes would catch issues proactively.
- **Better automated integration and load testing:** While all 19 unit/API tests pass using isolated temporary SQLite databases and mocks, adding a PostgreSQL service container to GitHub Actions CI would verify PostgreSQL-specific locking (`SELECT ... FOR UPDATE`), migrations, and load/concurrency behaviour directly in CI.
- **Staging environment before production:** Introducing a dedicated staging service and staging database before promoting changes to production would allow safe validation of schema migrations and environment changes.
- **More resilient retry/backoff behaviour for poor networks:** Adding transient database-connection retry with exponential backoff at startup and documenting client-side exponential backoff + offline queue guidelines for mobile field apps would further improve field reliability.
- **Multiple application instances and proper zero-downtime deployment:** The current Render Free tier runs a single instance that can sleep or drop connections during deploys/restarts. Moving to multiple always-on instances with rolling or blue-green deployments would provide true high availability.
- **More comprehensive structured logging:** Adding per-request correlation/request IDs, request latency fields, and `Idempotency-Key` outcome tags (created vs. replayed vs. conflict) to the JSON logger would make production troubleshooting much faster.
