# Tamana

Tamana is a task-management app with a FastAPI and SQLite backend and a static GitHub Pages demo. The backend supports user accounts, bearer-token authentication, profiles, administrator user listing, and user-owned tasks. The Pages demo is static and saves its tasks in the visitor's browser.

## Features

- Register and log in with a username and password
- Read and update the authenticated user's profile
- List user accounts with an administrator account
- Create, edit, complete, filter, search, and delete owned tasks
- Organize tasks with built-in tags (School, Work, House, Personal, and Other) or custom tags
- Keep backend data in SQLite at `data/tamana.db`
- Save Pages demo data in browser-local storage (not shared or synced across devices)

## Run locally

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` before running in a shared or production environment:

- Set `TAMANA_SECRET_KEY` to a unique, random signing key. Do not commit real secrets.
- Set `TAMANA_TOKEN_TTL_MINUTES` to a positive token lifetime in minutes.
- To provision an initial administrator, set both `TAMANA_ADMIN_USERNAME` and
  `TAMANA_ADMIN_PASSWORD`. The password must be at least eight characters; there is no default
  administrator password.

Start the application and open <http://127.0.0.1:8000>:

```powershell
python -m uvicorn app.main:app --reload --env-file .env
```

The database and supported legacy schema migrations are initialized when the app starts. User,
authentication, task, and tag operations use SQLAlchemy sessions and typed API schemas. The app
factory accepts a database path for isolated tests.

## Tests

Install the development dependencies and run the test suite from the repository root:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The API integration tests use temporary SQLite databases. They cover authentication, profile and
administrator access, password redaction, task ownership and filtering, SQL query shape, session
cleanup, rollback, and supported legacy database migrations. The unchanged Stage 1 API test file
was also run against this implementation: 9 passed.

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

## GitHub Pages demo

The Pages workflow publishes the static website from `frontend/` and Hugo documentation from
`docs/`. The public URLs are
<https://tomboyloychoy.github.io/csc-640-task-management-app/> and
<https://tomboyloychoy.github.io/csc-640-task-management-app/docs/> once Pages is enabled and the
deployment workflow completes. GitHub Pages cannot run FastAPI or SQLite; use the local instructions
above for the backend.

## Project layout

- `app/main.py` — FastAPI routes and application lifecycle
- `app/models.py` — SQLAlchemy user and task models
- `app/schemas.py` — typed API request and response schemas
- `app/security.py` — password hashing and JWT helpers
- `app/migrations.py` — explicit SQLite schema migrations
- `frontend/` — responsive browser interface
- `docs/` — Hugo project and API documentation
- `tests/` — API integration and persistence tests
