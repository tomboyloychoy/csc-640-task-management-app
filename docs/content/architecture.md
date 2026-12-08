---
title: "Application architecture"
description: "The Stage 2 application, static demo, and design principles."
---

## Application and data

The Stage 2 application combines a React frontend with a Python/FastAPI backend. FastAPI serves the
built frontend and JSON API. SQLAlchemy models and request-scoped sessions manage access to the
SQLite database, while Pydantic schemas define API inputs and outputs. Explicit migrations upgrade
supported existing SQLite schemas.

```text
Browser -> React frontend -> FastAPI API -> SQLAlchemy -> SQLite
                  (served by FastAPI)                    |
                                              Docker named volume
```

Docker Compose runs the application with SQLite data in a persistent named volume. The separate
GitHub Pages demo is a static React build: it uses browser-local storage and does not connect to
FastAPI or SQLite.

Stage 1 is the comparison baseline: it uses FastAPI and SQLite with direct, parameterized SQL and
more hand-managed validation. Stage 2 retains the ten API endpoints and core user workflows while
using higher-level database and validation tools.

## Design principles

- **Separation of concerns:** React handles the interface; FastAPI handles HTTP routes; SQLAlchemy
  and SQLite handle persistence. Backend modules separate schemas, security, database setup, and
  migrations from routes, although these layers still interact.
- **Reuse and maintainability:** Shared models, schemas, security helpers, and frontend components
  make common behavior easier to maintain; they do not guarantee maintainability by themselves.
- **Validation and errors:** Pydantic schemas and application checks validate requests. The API
  returns appropriate HTTP status codes and JSON `detail` messages for expected errors.
- **Authentication and authorization:** Protected endpoints use bearer tokens; task operations
  are scoped to their owner, and user listing requires administrator access.
- **Documented changes:** OpenSpec records project context, requirements, design decisions, and
  implementation tasks to give developers and AI assistants shared context. Git history records
  code changes; neither replaces code review or test verification.

## Code areas

| Area | Responsibility |
|---|---|
| `app/main.py` | FastAPI routes, application lifecycle, and authorization dependencies |
| `app/database.py`, `app/models.py`, `app/migrations.py` | Sessions, persistence models, and schema upgrades |
| `app/schemas.py`, `app/security.py` | API schemas and authentication helpers |
| `frontend/` | React interface and static demo |
| `tests/` | API, browser, acceptance, and container checks |
| `openspec/` | Project context and Stage 2 change artifacts |
| `Dockerfile`, `compose.yaml` | Image build, container configuration, and persistent volume |

For trade-offs and verification, see [design decisions]({{< relref "quality/design-decisions.md" >}})
and [verification]({{< relref "quality/verification.md" >}}).
