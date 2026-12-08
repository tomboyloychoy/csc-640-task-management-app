---
title: "Getting started"
description: "Run Tamana and its API acceptance tests with Docker."
---

## Requirements

- Docker Desktop with Docker Compose
- Git
- Git Bash on Windows or Bash on macOS/Linux only if using `setup.sh` (otherwise use Docker Compose directly)

Local Python and Node.js installations are not required.

## Get the repository

```bash
git clone --branch main https://github.com/tomboyloychoy/csc-640-task-management-app.git
cd csc-640-task-management-app
```

## Configure and run

Create `.env` from `.env.example` without replacing an existing file:

```powershell
# Windows PowerShell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```bash
# macOS/Linux
cp -n .env.example .env
```

Generate a signing key using Docker:

```bash
docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the printed value in `.env` as `TAMANA_SECRET_KEY`. Keep an existing key unchanged so current
users remain signed in. Start the application from the repository root:

```bash
docker compose up --build --detach --wait
```

Alternatively, run `bash setup.sh` from Git Bash on Windows or Bash on macOS/Linux. It starts the
same Compose application and waits up to 120 seconds for readiness. It requires the Docker engine
and configured `.env`; it does not create `.env` or generate the signing key.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The API documentation is at
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs); it is read-only. The SQLite database is
stored in the `tamana-stage2_tamana-data` Docker volume. Use `docker compose down` to stop the app
without deleting its data. Do not use `down --volumes` unless you intend to delete that database.

## Run the API acceptance tests

From the repository root, build and run the isolated acceptance image:

```bash
docker build --target acceptance --tag tamana-acceptance .
docker run --rm tamana-acceptance
```

This runs the API acceptance suite against temporary databases. It does not require `.env` or a
running application. CI additionally runs the browser tests and container HTTP/persistence checks.

## GitHub Pages demo

GitHub Pages hosts the [static browser demo](https://tomboyloychoy.github.io/csc-640-task-management-app/)
and [Hugo documentation](https://tomboyloychoy.github.io/csc-640-task-management-app/docs/). The
Pages demo saves tasks in the visitor's browser and does not provide the FastAPI backend.
