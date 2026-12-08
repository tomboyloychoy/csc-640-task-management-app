---
title: "Technology choices: benefits and costs"
description: "Understand the current application's engineering tools and trade-offs."
---

## Stage 1 baseline

Stage 1 implemented the API with FastAPI, SQLite, and parameterized SQL. It established the ten
endpoint contract, bearer authentication, user-owned tasks, and shared acceptance tests.

## Stage 2 implementation

Stage 2 preserves that API contract while using SQLAlchemy models and request-scoped sessions,
Pydantic request/response schemas, Docker Compose, and GitHub Actions. The React frontend is built
into the application image. [`comparison.md`](https://github.com/tomboyloychoy/csc-640-task-management-app/blob/main/comparison.md)
records the benefits, costs, and test results for the two stages.

## Runtime and data

The supported run instructions use Docker; local Python and Node.js installations are not needed
to start the app or run its Docker acceptance tests. Compose stores backend data in the
`tamana-stage2_tamana-data` volume. The GitHub Pages demo is a separate static app that stores tasks
in the visitor's browser.

These tools centralize common tasks but introduce dependencies and operational responsibilities.
SQLAlchemy sessions require correct cleanup and transaction handling; SQLite requires consistent
backups; and Docker volumes must be preserved during updates. Automated tests provide evidence for
specific behavior, not a guarantee of overall quality.

Continue to verify API behavior and data preservation, test supported migration paths, and inspect
important queries. Record observed results separately from expected benefits.
