---
name: pagila-migrate
description: Sets up Pagila in Docker Postgres and runs Alembic migrations for streaming_support. Use when configuring the database, restoring Pagila, running migrations, alembic upgrade, or fixing schema/health check issues.
---

# Pagila + Alembic setup

Order matters: **Pagila base schema first**, then **Alembic migrations**.

## 1. Start Postgres

```powershell
docker compose up -d postgres
```

Default URL (see `.env.example`):

`postgresql+asyncpg://pagila:pagila@localhost:5432/pagila`

## 2. Restore Pagila

Official dump: https://github.com/devrimgunduz/pagila

Use host `pg_restore` or `psql` against the `pagila` database, or run `./demo` to load `scripts/pagila_sql/` automatically.

Verify: `psql` or `\dt` shows Pagila tables (`film`, `customer`, `rental`, …).

## 3. Run migrations

From repo root with venv active:

```powershell
$env:DATABASE_URL="postgresql+asyncpg://pagila:pagila@localhost:5432/pagila"
.\.venv\Scripts\alembic upgrade head
```

Migrations add:

- `film.streaming_available` (boolean, default false)
- `streaming_subscription` + idempotent seed for `customer_id = 1` when that customer exists

## 4. Verify

- `GET /health` → `"database": "up"` and Alembic revision not `unknown`.
- Or: `alembic current` shows head revision.

## Re-run safety

`alembic upgrade head` is safe on an already-migrated DB (Alembic tracks versions). Seed insert in revision 0002 is idempotent. Avoid `downgrade` on shared dev DBs unless intentional.

## Docker API service

`docker compose up --build` starts API + Postgres; API entrypoint runs `alembic upgrade head` but **does not** auto-download Pagila — restore remains a one-time manual step on empty volumes.
