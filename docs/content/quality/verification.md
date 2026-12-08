---
title: "Verification and evidence"
description: "Interpret current test results and prioritize verification gaps."
---

Verification determines whether the implementation meets defined expectations. Evidence is specific to the check, code version, and environment that produced it; a passing test is not a guarantee of overall product quality.

## Observed test result

On 2026-12-08, the Docker acceptance image reported **11 passed** and one deprecation warning
concerning Starlette's `TestClient` integration with `httpx`. Reproduce the API acceptance run from
the repository root:

```bash
docker build --target acceptance --tag tamana-acceptance .
docker run --rm tamana-acceptance
```

The acceptance suite covers authentication, profiles, administrator access, task lifecycle and
ownership, filtering, validation, and tag behavior. It uses temporary databases and does not use
the Docker application volume or `data/tamana.db`. CI also runs the broader API and browser test
suites, then checks the HTTP API and task persistence across container recreation.

These results establish evidence only for the tested cases, not complete API correctness,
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

- Verify SQLite backup restoration and data integrity; the container persistence check does not
  verify backup recovery.
- Test migration failure recovery and preservation for any newly supported legacy schema.
- Review accessible keyboard flows and screen-reader feedback in the browser app.
- Define representative workload and latency targets before measuring performance.

Do not report a proposed check as completed evidence. When a check fails, preserve the reproduction, connect it to the violated criterion, fix the root cause, and add regression coverage.
