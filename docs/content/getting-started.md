---
title: "Getting started"
description: "Run Tamana and reproduce the current API test results."
---

## Requirements

- Python 3.10 or newer
- pip
- Node.js 22 and npm for the non-Docker frontend build

## Run locally

From the repository root, create and activate a virtual environment, install dependencies, and start the API:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the application. The database is created automatically at `data/tamana.db` when the server starts.

The local API is available at `http://127.0.0.1:8000/api`. FastAPI's interactive OpenAPI UI is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) while the local server is running.
FastAPI serves the generated React build from `frontend/dist`; rebuild it after frontend changes.

## Run tests

```powershell
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m playwright install chromium
python -m pytest
```

The checked-in API tests use a temporary SQLite database, so they do not depend on or modify `data/tamana.db`. To reproduce the current test evidence from the repository root, run `python -m pytest -q`. Read the output as evidence about only the cases exercised—not as proof that all quality criteria are met.

## Run with Docker

Install Docker Desktop and start its engine. Docker builds React without requiring local Node.js.
Copy `.env.example` to `.env`, set a unique random
`TAMANA_SECRET_KEY`, then run `bash setup.sh` from Git Bash or
`docker compose up --build --detach --wait` from PowerShell. The API listens at
`http://127.0.0.1:8000` and stores its SQLite database in the `tamana-stage2_tamana-data`
Docker volume. `docker compose down` stops the app without deleting that volume.

With the development dependencies installed, `bash .github/scripts/test-container.sh` builds an
isolated test project, runs acceptance tests in a container, checks the HTTP API, and verifies data
after container recreation. It removes its own test project and volume afterward.

## GitHub Pages demo

The Pages build hosts the static browser app and this Hugo learning guide. 
