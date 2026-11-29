---
title: "Verification and evidence"
description: "Interpret current test results and prioritize verification gaps."
---

Verification determines whether the implementation meets defined expectations. Evidence is specific to the check, code version, and environment that produced it; a passing test is not a guarantee of overall product quality.

## Observed test result

On 2026-12-04, running the Stage 2 `python -m pytest -q` suite reported **13 passed** and **1
deprecation warning**. Running the unchanged `stage-1:tests/test_api.py` suite against Stage 2
reported **9 passed** and the same warning. The warning concerns Starlette's `TestClient`
integration with `httpx`.

The Stage 2 tests use temporary SQLite paths and cover task lifecycle operations, user ownership,
tag scoping, filters, ordering, escaped search, validation, legacy schema and user migrations,
password redaction, request-session cleanup, and transaction rollback. SQLAlchemy engine events
confirm task ownership predicates, user lookup, escaped LIKE bindings, and query ordering. Every
test application uses a test-provided database path; the tests do not use `data/tamana.db`.

The Stage 1 API test assertions were not weakened; no behavior differences were observed in that
suite. These results establish evidence only for the tested cases, not complete API correctness,
accessibility, performance, deployment readiness, or all migration failure scenarios. Re-run checks
against the version being evaluated; results may differ across code and environments.

## Verification record

For important checks, record:

- **Criterion:** What expected behavior or quality property is being checked?
- **Version and environment:** Which revision, runtime, and relevant configuration?
- **Method:** Test, review, measurement, or user evaluation?
- **Observed result:** What actually happened, including failures and warnings?
- **Conclusion and limits:** What does this evidence support, and what does it not establish?
- **Follow-up:** Which risk or defect should be addressed next?

## Priority verification gaps

- Verify persistence across separate app lifespans using a temporary file-backed SQLite database.
- Test migration failure recovery and preservation for any newly supported legacy schema.
- Review accessible keyboard flows and screen-reader feedback in the browser app.
- Define representative workload and latency targets before measuring performance.

Do not report a proposed check as completed evidence. When a check fails, preserve the reproduction, connect it to the violated criterion, fix the root cause, and add regression coverage.
