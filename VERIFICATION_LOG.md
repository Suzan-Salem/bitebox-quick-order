# BiteBox Verification & Troubleshooting Log

Complete each test below, paste your terminal output or GitHub Actions run link, and mark `[x] Verified` before submitting.

## 1. Sold-Out Race Condition — `[ ] Verified`
- **Command run**: `python3 scripts/integration_test.py`
- **Expected**: Two simultaneous `POST /orders` calls for the last `Signature Burnt Cheesecake` (`stock_qty = 1`) produce one `201 Created` and one `409 Conflict`.
- **Captured Proof**:
  ```text
  [Paste terminal output here]
  ```

## 2. Database Startup Delay — `[ ] Verified`
- **Command run**: `docker compose up -d && docker compose ps && docker compose logs db api`
- **Expected**: `db` passes `pg_isready` healthcheck before `api` starts accepting requests (no crash loops).
- **Captured Proof**:
  ```text
  [Paste docker compose ps and logs here]
  ```

## 3. Bad Environment Variable in CI — `[ ] Verified`
- **Test performed**: Temporarily test missing/malformed `DATABASE_URL` in a feature branch PR (or local run).
- **Expected**: Startup fails immediately with `FATAL CONFIG ERROR: DATABASE_URL is missing...` and CI exits non-zero.
- **Captured Proof**:
  ```text
  [Paste CI run URL or error log here]
  ```

## 4. Container Restart Persistence — `[ ] Verified`
- **Commands run**:
  1. `curl -s http://localhost:8000/orders` (before restart)
  2. `docker compose down`
  3. `docker compose up -d`
  4. `curl -s http://localhost:8000/orders` (after restart)
- **Expected**: All menu items and orders remain intact via `bitebox_pgdata`.
- **Captured Proof**:
  ```text
  [Paste before/after curl output here]
  ```

## Team Contribution Summary (3 Students)
- **Student 1 (SITI UMAIRAH NADHIRAH BINTI AZARULLAH )**: Backend API, PostgreSQL schema, `SELECT ... FOR UPDATE` locking, unit tests.
- **Student 2 (Souzan Altahan)**: Multi-stage `Dockerfile`, `docker-compose.yml`, branch protection, 3-stage GitHub Actions pipeline & GHCR.
- **Student 3 (DAARSHINI A/P JEEVAN)**: MIT App Inventor mobile client (`BiteBox.aia`/`.apk`), `README.md`, 4-scenario verification log.
