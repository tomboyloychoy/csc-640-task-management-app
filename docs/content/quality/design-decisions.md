---
title: "Design decisions"
description: "Document rationale, alternatives, consequences, and verification."
---

Good design documentation explains why a choice fits a product need, what alternatives were considered, what the choice costs, and which evidence would prompt a change. A framework or language does not guarantee quality by itself.

## Current implementation: FastAPI, SQLAlchemy, and Pydantic

The backend uses Python, FastAPI, SQLite, SQLAlchemy models and request-scoped sessions for users
and tasks, and Pydantic schemas for API inputs and outputs. `app/migrations.py` explicitly upgrades
supported SQLite schemas; schema changes are not delegated to `create_all()`. Password hashing,
JWT creation/validation, and auth dependencies are centralized in the application security layer.

**Benefits:** Persistence and transaction handling are shared through SQLAlchemy; typed API
boundaries and user-scoped queries make key constraints visible in code. Tests verify temporary
database isolation, owner filters, query ordering, literal search, session cleanup, and rollback.

**Costs and risks:** ORM sessions and query construction introduce abstraction and lifecycle
concerns. SQLite remains the supported backend, and migrations still require explicit testing and
recovery planning.

**Revisit when:** Workload, deployment, data growth, or reliability requirements justify evaluating a
different database or migration framework.

## Frontend: React and Vite

The browser interface uses React components and Vite to support future UI growth. The same build
serves the authenticated FastAPI application and the separate browser-local Pages demo. Component
reuse comes with a Node.js build dependency; browser tests cover both modes and the Pages subpath.

## Decision record format

For future architectural or product decisions, capture:

1. **Context:** The user need, quality criterion, and constraints.
2. **Options:** Plausible alternatives, including keeping the current approach.
3. **Decision and rationale:** Why the chosen option best fits the current context.
4. **Consequences:** Benefits, costs, risks, and operational implications.
5. **Verification:** Evidence needed to confirm the expected outcome.
6. **Revisit trigger:** Conditions that would justify changing the decision.
