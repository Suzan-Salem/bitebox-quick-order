# BiteBox Quick-Order — DevOps Essentials Team Project

A containerized coffee-shop ordering backend (FastAPI + PostgreSQL), native Android mobile app (Kotlin/XML), and 3-stage GitHub Actions CI/CD pipeline for **BiteBox**.

## Architecture Overview

- **Mobile Client (`mobile/`)**: Native Android app built in Android Studio using Kotlin and XML (`MainActivity` for menu browsing and cart management; `CheckoutActivity` for customer details, `HH:MM` pickup time, payment method, and order confirmation). Connects to the backend API at `http://10.0.2.2:8000` on the Android Emulator.
- **Backend API (`backend/`)**: Python FastAPI service packaged in a multi-stage, non-root `Dockerfile`. Enforces F&B domain rules (future pickup times, order total math, and PostgreSQL `SELECT ... FOR UPDATE` row-level locking to prevent sold-out race conditions).
- **Database (`db`)**: PostgreSQL 16 with a named persistent volume (`bitebox_pgdata`) and `pg_isready` healthcheck.
- **CI/CD (`.github/workflows/ci.yml`)**:
  1. **Stage 1**: Ruff linting, `.env.example` validation, and `pytest` unit tests.
  2. **Stage 2**: Docker Compose build, `/health` verification, and live end-to-end API + race-condition integration tests.
  3. **Stage 3 (`main` only)**: Commit-SHA tagged Docker image published to `ghcr.io` and mobile project artifact check.

## Required Environment Variables

Copy `.env.example` to `.env` before running locally:

```bash
cp .env.example .env
```

| Variable | Description | Example |
| :--- | :--- | :--- |
| `POSTGRES_USER` | PostgreSQL username | `bitebox_user` |
| `POSTGRES_PASSWORD` | PostgreSQL password | `change_me_strong_password` |
| `POSTGRES_DB` | PostgreSQL database name | `bitebox_db` |
| `DATABASE_URL` | Full PostgreSQL DSN | `postgresql://bitebox_user:change_me_strong_password@db:5432/bitebox_db` |
| `APP_PORT` | Host port exposed by API | `8000` |
| `APP_ENV` | Runtime environment | `development` |

## Docker Compose Lifecycle Commands

```bash
# Build and start in background
docker compose up -d --build

# Check service health
docker compose ps

# View API & DB logs
docker compose logs -f api db

# Clean teardown (preserves named volume bitebox_pgdata)
docker compose down

# Restart and verify data persistence
docker compose up -d
```

## Running Tests Locally

```bash
# Unit tests
PYTHONPATH=backend pytest -v backend/tests/

# Integration & race-condition test (while Compose stack is running)
python3 scripts/integration_test.py
```

## Known Limitations

- The Android Emulator routes `10.0.2.2` to the host machine's `localhost`; physical Android devices on local Wi-Fi must target the host machine's LAN IP (e.g., `http://192.168.x.x:8000`) in `MainActivity.kt` and `CheckoutActivity.kt`.
