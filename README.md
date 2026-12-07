# Tamana

Tamana is a task-management app with a React frontend, FastAPI and SQLite backend, and a static GitHub Pages demo. The backend supports user accounts, bearer-token authentication, profiles, administrator user listing, and user-owned tasks. The Pages demo is static and saves its tasks in the visitor's browser.

## Features

- Register and log in with a username and password
- Read and update the authenticated user's profile
- List user accounts with an administrator account
- Create, edit, complete, filter, search, and delete owned tasks
- Organize tasks with built-in tags (School, Work, House, Personal, and Other) or custom tags
- Keep backend data in SQLite at `data/tamana.db`
- Save Pages demo data in browser-local storage (not shared or synced across devices)

## Setup

Clone the repository and run the following instructions from its root. If you already have the
repository, skip the clone.

```bash
git clone --branch main https://github.com/tomboyloychoy/csc-640-task-management-app.git
cd csc-640-task-management-app
```

### Option 1: Run locally

Install Python 3.12 (tested) or newer and Node.js 22. On Windows, run these commands in PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

If `.env` still has the placeholder, copy the printed key into it as `TAMANA_SECRET_KEY`. The
copy command does not overwrite an existing `.env`. Keep the key stable: changing it signs out
existing users. Do not commit the key or `.env`. Then start the app:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env
```

On macOS/Linux, use Bash:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
cp -n .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

If `.env` still has the placeholder, copy the printed key into it as `TAMANA_SECRET_KEY`. The
copy command does not overwrite an existing `.env`. Start the app with the environment activated:

```bash
python -m uvicorn app.main:app --reload --env-file .env
```

Open <http://127.0.0.1:8000>, register an account, and log in. Press Ctrl+C to stop the server.
The database is created at `data/tamana.db`. After changing the frontend, rebuild it with
`npm.cmd --prefix frontend run build` on Windows or `npm --prefix frontend run build` on
macOS/Linux; FastAPI serves the generated `frontend/dist` directory.
`requirements.txt` contains both application and test dependencies.

The versions used for testing were:

- Python 3.12.7 and pip 24.2 locally on Windows.
- Python 3.12.16 and pip 25.0.1 in the Docker application image.
- Node.js 22.23.5 and npm 10.9.9 in the Docker frontend build.
- React 19.3.1 and Vite 6.4.6, locked in `frontend/package-lock.json`.

Python versions above 3.12 have not been verified. Docker image tags track the Python
3.12 and Node.js 22 release series, so their exact versions may change. Python dependencies are
pinned in `requirements.txt`.

**Alternative: use `run.sh`.** After completing the local setup and configuring `.env`, you can
start the app from Bash instead of running the Uvicorn command above. On Windows, use Git Bash:

```bash
# Windows Git Bash
source .venv/Scripts/activate
bash run.sh
```

```bash
# macOS/Linux
source .venv/bin/activate
bash run.sh
```

The script installs the locked frontend dependencies, rebuilds the frontend, and starts the app
without auto-reload. It does not create the virtual environment, install Python dependencies, or
configure `.env`. Press Ctrl+C to stop it.

### Option 2: Run with Docker

Install Docker Desktop with Compose and start its engine. No local Python or Node.js installation
is needed. Create `.env` without overwriting an existing file:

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

If `.env` still has the placeholder, copy the printed value into it as `TAMANA_SECRET_KEY`.
Keep an existing key unchanged so users remain signed in. Then run:

```bash
docker compose up --build --detach --wait
```

Alternatively, run `bash setup.sh` from Git Bash on Windows or Bash on macOS/Linux. It runs the
same Docker Compose startup with a 120-second readiness timeout. It requires Docker and the
configured `.env`; it does not create `.env` or configure the signing key.

Open <http://127.0.0.1:8000>. Docker stores data separately from the local Python setup in the
`tamana-stage2_tamana-data` volume. Use `docker compose down` to stop the app without deleting
the data. Do not use `down --volumes` unless you intend to delete that database.

### Optional configuration

- `TAMANA_TOKEN_TTL_MINUTES`: positive token lifetime in minutes.
- `TAMANA_DATABASE_PATH`: local SQLite path; Docker uses its own volume.
- `TAMANA_ADMIN_USERNAME` and `TAMANA_ADMIN_PASSWORD`: set both to create an initial administrator
  at startup. The password must contain at least eight characters; there is no default password.
  An existing account with that username is not changed.

## Tests

After completing the local setup, install Chromium and run the tests:

```powershell
# Windows
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q
```

```bash
# macOS/Linux, with .venv activated
python -m playwright install chromium
python -m pytest -q
```

The tests cover the API and React interface, using temporary databases. Container-only tests are
skipped unless the container test script is used.

To build the image, test its HTTP API, and confirm its SQLite data survives container recreation,
first complete the local setup and then run in Git Bash (or Bash on macOS/Linux):

```bash
bash .github/scripts/test-container.sh
```

The script runs the acceptance suite inside an image, then exercises the running HTTP API and
verifies a task's ID survives container recreation. It creates and removes only its uniquely named
test project, volume, and images; it does not use the application volume. Its fixed credentials
are for the isolated test only.

## API

All task and tag endpoints require a bearer token. Only an administrator can list users.

| Method | Path | Authorization | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register a user |
| `POST` | `/api/auth/login` | Public | Log in and receive a bearer token |
| `GET` | `/api/users/me` | User | Read the authenticated user's profile |
| `PATCH` | `/api/users/me` | User | Update the authenticated user's profile |
| `GET` | `/api/admin/users` | Admin | List user profiles without password hashes |
| `GET` | `/api/tasks` | User | List owned tasks with status/tag/search filters |
| `POST` | `/api/tasks` | User | Create an owned task |
| `PUT` | `/api/tasks/{task_id}` | User | Update an owned task |
| `DELETE` | `/api/tasks/{task_id}` | User | Delete an owned task |
| `GET` | `/api/tags` | User | List built-in and in-use tags for the current user |

Interactive API documentation is available at <http://127.0.0.1:8000/docs>. The docs UI is
read-only; use the browser test page at <http://127.0.0.1:8000/test-page> or an API client to send
requests.
`GET /healthz` is an unauthenticated readiness check; it returns `{"status":"ok"}` only when
the database query succeeds, and a generic HTTP 503 on a database error.

### Test with Postman

With the local app running, use `http://127.0.0.1:8000` as the base URL:

1. Send `POST /api/auth/register` with a JSON body such as
   `{"username":"postman_user","password":"Secret123!","display_name":"Postman User"}`.
2. Send `POST /api/auth/login` with the same username and password, then copy `access_token` from
   the response.
3. For protected requests, select **Bearer Token** in Postman's Authorization tab and paste the
   token. For example, call `GET /api/users/me` or `GET /api/tasks`.

## GitHub Pages demo

The Pages workflow publishes the tested React build from `frontend/dist` and Hugo documentation
from `docs/`. The public URLs are
<https://tomboyloychoy.github.io/csc-640-task-management-app/> and
<https://tomboyloychoy.github.io/csc-640-task-management-app/docs/> once Pages is enabled and the
deployment workflow completes. GitHub Pages cannot run FastAPI or SQLite; use the local instructions
above for the backend.

## CI and production deployment

The CI workflow runs on pull requests targeting `main` and on pushes to `main`. The `stage-2`
branch is retained for records and does not trigger CI or deployment. CI builds the React frontend,
installs `requirements.txt`, checks Python syntax, runs the test suite, and builds and tests Docker
Compose with an isolated database. Pages publishes the tested frontend artifact, and optional Docker deployment runs only after those checks
pass on a push to `main`;
pull-request jobs do not receive production secrets. Configure GitHub branch protection for
`main` to require the `CI / test` check and restrict bypasses. This repository setting must be
enabled in GitHub; a workflow alone cannot enforce merge protection.

The Pages job publishes the browser-local demo and Hugo documentation. Configure GitHub Pages to
use GitHub Actions. The optional deployment job runs Docker Compose on a Windows computer.
The local application provides registration and login, stores the bearer token in browser local
storage, and sends it with authenticated requests. Sign-out removes the token. The Pages demo
continues to use separate browser-local task storage without backend authentication.

### Optional deployment on your Windows computer

1. Protect `main` and restrict the GitHub `production` environment to `main`; enable required
   reviewers if available. Add the environment secret `TAMANA_SECRET_KEY`, using a unique random
   value that stays unchanged between deployments. If an initial administrator is needed, also
   add both `TAMANA_ADMIN_USERNAME` and `TAMANA_ADMIN_PASSWORD` as environment secrets.
2. Install Docker Desktop and a GitHub Actions self-hosted Windows x64 runner with the custom
   label `tamana`. The runner account must be able to access the running Docker engine. Keep the
   computer and runner online when deployment is needed.
3. Only after the runner and secrets are ready, set the **repository** Actions variable
   `ENABLE_SELF_HOSTED_DEPLOY` to `true`. A successful push to `main` then deploys through the
   protected environment. The job rejects a stale commit and checks readiness and the frontend.
   The job is skipped while the variable is unset.

Self-hosted runners execute repository code with access to the computer and Docker. Use only a
trusted, dedicated runner, protect `main` against untrusted changes, and never run pull-request
code on it. The application is bound to localhost: public access requires a separately reviewed
HTTPS reverse proxy or secure tunnel, network configuration, and a domain. Do not expose port 8000
directly to the internet. This optional deployment has not yet been verified on a configured
GitHub runner.

### Persistence smoke test and recovery

The isolated container test checks persistence after container recreation. After configuring the
actual runner, independently verify persistence there and record the result. Regularly make and
test SQLite-consistent backups using SQLite's online backup API (for example,
`sqlite3.Connection.backup`) and store them securely outside the Docker volume. Before a schema
change, verify a backup. For recovery, stop writes and the app, preserve the current database,
restore a verified backup, restart, and check readiness and account/task access. Restoring a backup
loses later changes. A code rollback does not undo migrations; verify schema compatibility before
running an older image.

## Project layout

- `app/main.py` — FastAPI routes and application lifecycle
- `app/models.py` — SQLAlchemy user and task models
- `app/schemas.py` — typed API request and response schemas
- `app/security.py` — password hashing and JWT helpers
- `app/migrations.py` — explicit SQLite schema migrations
- `frontend/` — React/Vite browser interface and build configuration
- `docs/` — Hugo project and API documentation
- `tests/` — API integration and persistence tests
- `Dockerfile`, `compose.yaml`, `setup.sh`, `run.sh` — packaging and startup
- `comparison.md` — engineering comparison and verification evidence
