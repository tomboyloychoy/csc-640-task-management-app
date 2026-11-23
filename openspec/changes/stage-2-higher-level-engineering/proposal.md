# Stage 2: higher-quality task-management product

## Summary

Develop Stage 2 into a complete, deployable Tamana product. Retain the Stage 1 capabilities while
raising implementation and delivery quality with SQLAlchemy persistence, Pydantic schemas,
automated CI, and CD workflows that publish the static site and deploy the Python application.

## Motivation

Stage 1 establishes the low-level working baseline using direct SQLite SQL. It already includes
user registration and login, JWT authentication, profile management, administrator access, and
per-user task ownership. Stage 2 must preserve this full product scope while improving consistency,
maintainability, verification, and delivery. It is not limited to a persistence-layer refactor.

The Stage 1 branch and its tests provide implementation and behavior evidence. They are a baseline
for comparison, not a reason to exclude existing features or freeze every behavior without review.
Any intended behavior change must be described in the Stage 2 specifications and tested.

## Scope

- Replace direct SQL persistence with SQLAlchemy models, sessions, and queries for users and tasks.
- Introduce Pydantic request/response schemas and deliberate validation across the API.
- Retain and verify all ten Stage 1 API routes, including authentication, profile, admin, task, and
  tag behavior.
- Preserve secure password hashing, token validation, admin authorization, and user/task isolation.
- Migrate existing SQLite data safely, including legacy email-to-username migration and unowned
  legacy tasks where applicable.
- Improve automated testing and add continuous integration quality gates.
- Publish the static Pages demo and documentation, and deploy the complete Python application
  through a CI/CD workflow.
- Document configuration, migration, testing, deployment, and observed Stage 1/Stage 2 results.

## Out of scope

- Features unrelated to the agreed Stage 2 product and quality goals.
- Replacing SQLite with another database unless the storage/deployment design requires it and that
  change is separately reviewed and specified.
- Treating the GitHub Pages static demo as a host for the FastAPI backend.
- Silently removing existing Stage 1 capabilities or changing behavior without updating the
  relevant specification and tests.

## Product and quality requirements

- The Stage 2 application includes registration, login, authenticated profile read/update,
  administrator-only user listing, and authenticated task CRUD/tag operations.
- Authentication, authorization, password hashing, and task ownership must remain enforced.
- API request validation must be explicit, typed, and tested; errors must be clear and must not
  expose credentials, hashes, tokens, or internal exception details.
- Existing user and task data must remain available after an upgrade. Migration behavior, failure
  handling, and rollback/recovery must be tested before deployment.
- Automated CI must run relevant checks and tests for proposed changes. Production deployment must
  be gated on successful CI and must not expose production secrets to untrusted pull requests.
- CD must publish the static site and deploy the Python application to Render.
- Production SQLite data must be stored durably on a Render persistent disk, with the database path
  configurable through environment settings.
- Use a paid Render web service with a persistent disk.
- The project accepts the disk-backed service's single-instance and brief deployment-downtime
  limitations for this Stage 2 plan.

## Stage 1 comparison

Use the Stage 1 branch as the baseline for behavior and measured project outcomes. Keep test inputs
and acceptance expectations equivalent where the behavior is retained. Where Stage 2 intentionally
changes behavior, record the reason, specification, and test evidence instead of describing the
change as parity. Compare observed engineering and delivery outcomes; do not claim improvements
that have not been measured.
