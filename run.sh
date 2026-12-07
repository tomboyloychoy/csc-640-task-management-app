#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  echo "Create .env from .env.example and set TAMANA_SECRET_KEY first." >&2
  exit 1
fi
npm --prefix frontend ci
npm --prefix frontend run build
exec "${PYTHON:-python}" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file .env
