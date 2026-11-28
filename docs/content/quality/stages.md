---
title: "Technology evolution: benefits and costs"
description: "Compare the Stage 1 direct-SQL baseline with the Stage 2 implementation."
---

Stage 1 used direct SQL. The current Stage 2 implementation uses SQLAlchemy for user and task
persistence, Pydantic for API schemas, and OpenSpec for change requirements. The available tests
provide behavior evidence; they do not establish measured improvements in development effort or
overall quality.

## Stage 1 and Stage 2 approaches

| Concern | Stage 1: FastAPI + direct SQL + SQLite | Stage 2: FastAPI + SQLAlchemy + Pydantic + OpenSpec |
|---|---|---|
| Learning and visibility | SQL, schema, and queries are explicit; contributors need to keep validation, row mapping, and query conventions consistent. | SQLAlchemy models and typed schemas establish shared structure; contributors must learn ORM sessions, schema boundaries, and the specification workflow. |
| Validation | Hand-written rules keep the baseline simple, but consistency and boundary coverage are the team's responsibility. | Pydantic centralizes typed request/response validation; schema complexity and error handling add maintenance cost. |
| Persistence | Direct SQL gives query-level control and SQLite has low local setup cost; repeated mapping and evolving relationships may increase complexity. | SQLAlchemy organizes persistence and transactions; it introduces abstraction, session lifecycle concerns, and ORM-specific failure modes. |
| Change planning | Small changes can be implemented with little process overhead; requirement detail may be implicit unless documented. | OpenSpec records change intent and acceptance criteria; the team must maintain the added specification artifacts and review process. |
| Verification | Tests exercised representative behavior against direct SQLite calls. | Regression tests cover API parity, migrations, session cleanup, rollback, generated SQL, and isolated databases; the ORM does not replace verification. |

## How to evaluate the approaches

To determine whether the Stage 2 tools improve this product:

1. Select the same representative change for both approaches, such as adding a validated task field and a corresponding filter.
2. Define identical acceptance criteria, API compatibility expectations, and boundary tests.
3. Record implementation and review effort, defects found, test coverage, and contributor experience.
4. Compare the resulting code and observed test outcomes; distinguish measurements from opinions and predictions.
5. Compare observed effort and quality; retain or revise the current approach based on evidence.

## Migration safeguards

Continue to verify API behavior and SQLite data preservation as the implementation evolves. Test each
supported migration path, isolate request sessions, and inspect generated SQL for important query
paths. Treat each tool as an aid to consistent practice—not as a substitute for clear requirements,
review, or evidence.
