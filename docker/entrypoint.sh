#!/usr/bin/env sh
set -eu

python /app/docker/wait_for_db.py
cd /app
alembic upgrade head
exec "$@"
