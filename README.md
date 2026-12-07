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

## Run locally

Python 3.10 or newer and Node.js 22 are required for the non-Docker setup. Python 3.12.7 was used
for the verified setup; other versions have not been verified. Clone the `main` branch and run the
commands from the repository root. Docker builds the frontend without a local Node installation.

### Windows (PowerShell)

```powershell
git clone --branch main --single-branch https://github.com/tomboyloychoy/csc-640-task-management-app.git
Set-Location csc-640-task-management-app
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

### macOS/Linux (Bash)

```bash
git clone --branch main --single-branch https://github.com/tomboyloychoy/csc-640-task-management-app.git
cd csc-640-task-management-app
python3.12 --version
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
cp -n .env.example .env
```

`requirements-dev.txt` installs the runtime packages and test tools. `.env` is ignored by Git; the
copy commands leave an existing `.env` untouched. Replace the placeholder `TAMANA_SECRET_KEY` in
`.env` with a locally generated key. Generate one with Python:

The React/Vite build creates `frontend/dist`, which FastAPI serves. Re-run
`npm --prefix frontend run build` after changing frontend source, before running the application or
browser tests. Build artifacts and `node_modules` are not committed.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

On macOS/Linux, run the same command using `python -c` from the activated virtual environment.
Changing the signing key invalidates existing tokens, so users must log in again.

- Set `TAMANA_SECRET_KEY` to a unique, random signing key. Do not commit real secrets.
- Set `TAMANA_TOKEN_TTL_MINUTES` to a positive token lifetime in minutes.
- Set `TAMANA_DATABASE_PATH` to an SQLite file path to override `data/tamana.db`. An explicit
  path supplied to `create_app()` takes precedence, including in tests.
- To provision an initial administrator, set both `TAMANA_ADMIN_USERNAME` and
  `TAMANA_ADMIN_PASSWORD`. The password must be at least eight characters; there is no default
  administrator password. Provisioning only creates the account if that username does not already
  exist.

Install Chromium for browser tests, then run the complete test suite:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q
```

The same command works on macOS/Linux with the virtual environment activated.

Start the application and open <http://127.0.0.1:8000>:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env
```

On macOS/Linux with the virtual environment activated, use
`python -m uvicorn app.main:app --reload --env-file .env`.
The database and supported legacy schema migrations are initialized when the app starts. User,
authentication, task, and tag operations use SQLAlchemy sessions and typed API schemas. The app
factory accepts a database path for isolated tests.

### Run with Docker

Install Docker Desktop with the Compose plugin and start its engine. Configure `.env` as above,
including a unique random `TAMANA_SECRET_KEY`. From the repository root in Git Bash:

```bash
bash setup.sh
```

Alternatively, run `docker compose up --build --detach --wait` in PowerShell. The API listens
only on this computer at <http://127.0.0.1:8000>. Docker stores its SQLite database in the
`tamana-stage2_tamana-data` named volume; it is separate from the local Python database.
`docker compose down` stops the app without deleting that volume. Never use `down --volumes`
unless you intentionally want to delete that database.

For the non-Docker setup, `bash run.sh` installs the locked frontend dependencies, builds React, and
starts the locally installed Python application using `.env`. The scripts are project-specific wrappers around the
[Docker Compose CLI](https://docs.docker.com/reference/cli/docker/compose/up/) and
[Uvicorn CLI](https://www.uvicorn.org/settings/).

## Tests

Install the development dependencies and run the test suite from the repository root:

```powershell
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m playwright install chromium
python -m pytest -q
```

The API integration tests use temporary SQLite databases. They cover authentication, profile and
administrator access, password redaction, task ownership and filtering, SQL query shape, session
cleanup, rollback, and supported legacy database migrations. The API acceptance suite is in
`tests/test_acceptance.py`. Browser tests exercise registration, login, session restoration,
sign-out, user isolation, and the static demo.

To build the image, start an isolated Compose project, test its HTTP API, and confirm its SQLite
data survives container recreation, install the development dependencies and run in Git Bash:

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
installs `requirements-dev.txt`, checks Python syntax, runs the test suite, and builds and tests Docker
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
- `Dockerfile`, `compose.yaml`, `setup.sh`, `run.sh` — application packaging and startup
- `comparison.md` — engineering comparison and verification evidence
