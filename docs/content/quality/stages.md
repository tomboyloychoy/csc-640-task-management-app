---
title: "Technology choices: benefits and costs"
description: "Understand the current application's engineering tools and trade-offs."
---

Tamana uses FastAPI for HTTP routes, SQLAlchemy for persistence, Pydantic for request and response
validation, and SQLite for local data. Docker packages the application for repeatable startup.

These tools centralize common tasks but introduce dependencies and operational responsibilities.
SQLAlchemy sessions require correct cleanup and transaction handling; SQLite requires consistent
backups; and Docker volumes must be preserved during updates. Automated tests provide evidence for
specific behavior, not a guarantee of overall quality.

Continue to verify API behavior and data preservation, test supported migration paths, and inspect
important queries. Record observed results separately from expected benefits.
