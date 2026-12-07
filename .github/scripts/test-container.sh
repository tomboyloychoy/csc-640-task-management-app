#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

export COMPOSE_PROJECT_NAME="tamana-test-$(python -c 'import secrets; print(secrets.token_hex(8))')"
export TAMANA_HOST_PORT=0
export TAMANA_SECRET_KEY="ci-test-only-not-a-production-secret"
export TAMANA_ADMIN_USERNAME="testadmin"
export TAMANA_ADMIN_PASSWORD="TestAdminPassword123!"
export TAMANA_ADMIN_DISPLAY_NAME="Test Administrator"
export TAMANA_TOKEN_TTL_MINUTES=60

if docker volume inspect "${COMPOSE_PROJECT_NAME}_tamana-data" > /dev/null 2>&1 \
  || [ -n "$(docker compose --project-name "$COMPOSE_PROJECT_NAME" ps --all --quiet)" ]; then
  echo "Test project already exists; refusing to overwrite it." >&2
  exit 1
fi
cleanup() {
  docker compose --project-name "$COMPOSE_PROJECT_NAME" down --volumes --remove-orphans
  if docker image inspect "${COMPOSE_PROJECT_NAME}-app" > /dev/null 2>&1; then
    docker image rm "${COMPOSE_PROJECT_NAME}-app"
  fi
  if docker image inspect "${COMPOSE_PROJECT_NAME}-acceptance" > /dev/null 2>&1; then
    docker image rm "${COMPOSE_PROJECT_NAME}-acceptance"
  fi
}
trap cleanup EXIT

bash setup.sh
docker build --target acceptance --tag "${COMPOSE_PROJECT_NAME}-acceptance" .
docker run --rm "${COMPOSE_PROJECT_NAME}-acceptance"
address="$(docker compose port app 8000)"
port="${address##*:}"
export TAMANA_TEST_BASE_URL="http://127.0.0.1:${port}"
python -m pytest -q tests/test_container_api.py
export TAMANA_TEST_TASK_ID="$(python -c '
import os
import httpx
with httpx.Client(base_url=os.environ["TAMANA_TEST_BASE_URL"]) as client:
    login = client.post("/api/auth/login", json={"username": "container_user", "password": "TestPassword123!"})
    login.raise_for_status()
    tasks = client.get("/api/tasks", headers={"Authorization": "Bearer " + login.json()["access_token"]})
    tasks.raise_for_status()
    print(tasks.json()[0]["id"])
')"
docker compose up --detach --force-recreate --wait --wait-timeout 120
address="$(docker compose port app 8000)"
port="${address##*:}"
export TAMANA_TEST_BASE_URL="http://127.0.0.1:${port}"
export TAMANA_TEST_PERSISTENCE=1
python -m pytest -q tests/test_container_api.py::test_container_persistence_after_recreate
