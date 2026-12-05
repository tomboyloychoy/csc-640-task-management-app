# Stage 2 implementation tasks

## 1. Restore the complete Stage 1 product scope

- [x] Compare the `stage-1` branch with the current `stage-2` application and record the missing
  product capabilities.
- [x] Implement the Stage 1 user workflows in the Stage 2 application: registration, login,
  profile read/update, administrator user listing, and task ownership/isolation.
- [x] Bring over/adapt focused tests for the ten API routes, password redaction, token/role checks,
  and cross-user task isolation.
- [x] Keep direct SQL for this checkpoint so the product behavior is restored before changing the
  persistence approach.

Comparison recorded: the Stage 2 baseline lacked registration/login, profiles, administrator
listing, task ownership/isolation, password redaction, bearer-token checks, legacy migrations,
and the Stage 1 API browser/test coverage. These were restored from the `stage-1` baseline.

## 2. Add direct dependencies and configuration

- [x] Add SQLAlchemy, Pydantic, and the required password-hashing/JWT libraries as explicit
  dependencies with compatible version bounds.
- [x] Document and validate configuration for token signing/expiry and initial administrator
  provisioning; do not commit real secrets.
- [x] Install from the manifests and run the complete test suite.

## 3. Introduce SQLAlchemy session infrastructure

- [x] Add engine and session-factory setup while keeping `create_app(database_path)` usable with
  temporary SQLite databases.
- [x] Add request-scoped sessions with deterministic close and rollback behavior.
- [x] Initialize/dispose database resources through the application lifecycle.
- [x] Keep routes functional while infrastructure is introduced.

## 4. Map users and tasks and plan migrations

- [x] Define SQLAlchemy models for both existing tables, including user roles, password hashes,
  task ownership, existing field constraints, and indexes.
- [x] Implement explicit migration handling for existing schemas; do not rely on `create_all()` to
  upgrade databases.
- [x] Preserve IDs, user/task data, roles, and legacy unowned tasks. Preserve the supported
  email-to-username migration path.
- [x] Test fresh database setup and each existing migration path with temporary databases.

## 5. Add typed API schemas and security helpers

- [x] Define Pydantic input/output schemas for registration, login, profiles, users, and tasks.
- [x] Centralize Stage 1-compatible validation and explicitly record any approved behavior changes.
- [x] Encapsulate password hashing, token creation/validation, authenticated-user resolution, and
  administrator authorization behind typed helpers/dependencies.
- [x] Test schema boundaries, error responses, token expiry, and secret/password redaction.

## 6. Migrate authentication and user routes

- [x] Replace direct SQL in registration, login, profile read/update, and administrator user listing
  with SQLAlchemy operations.
- [x] Preserve password hashing, username uniqueness, token behavior, profile fields, and role
  checks.
- [x] Verify non-admin users cannot list accounts and no endpoint exposes password hashes.

Behavior change approved by the authentication configuration requirement: administrator
provisioning now requires both environment-provided username and password; the previous
`admin123` fallback is removed.

## 7. Migrate task and tag routes

- [x] Replace direct SQL in task create/list/update/delete and tag listing with SQLAlchemy queries.
- [x] Enforce authenticated-user ownership for every task operation.
- [x] Preserve filtering, escaped search, ordering, response fields/types, and error behavior unless
  an approved Stage 2 requirement explicitly changes them.
- [x] Verify one user's operations cannot read, update, or delete another user's tasks.

## 8. Complete migration and security verification

- [x] Add regression tests for schema upgrades, legacy user conversion, task ownership, session
  cleanup, transaction rollback, and data preservation.
- [x] Inspect generated SQL for important task and user query paths.
- [x] Run the Stage 1 behavior suite against Stage 2, documenting intentional differences rather
  than weakening assertions.
- [x] Confirm automated tests use isolated databases and never modify `data/tamana.db`.

Verification record: the unchanged Stage 1 API suite passed against Stage 2 (9 passed); no
behavior differences were observed in that suite. The expanded Stage 2 suite passed (13 passed).
All tests create or use temporary SQLite database paths; SQLAlchemy query tests observed owner
filters, escaped LIKE parameters, case-insensitive tag filtering, and ordering. Request session
checkout/checkin counts balanced, and a flushed write was absent after a simulated request failure.

## 9. Add continuous integration

- [ ] Add GitHub Actions CI for pull requests and pushes to the development and production branches.
- [ ] Install dependencies from manifests and run tests plus justified static quality checks.
- [ ] Ensure failures block merge/deployment and pull-request workflows receive no production
  secrets.

## 10. Publish and deploy with CD

- [ ] Configure the Render web service, production environment/secrets, and a persistent disk at a
  path supported by the application's configurable SQLite database setting.
- [ ] Provision the approved paid Render service and disk, documenting the accepted single-instance
  and brief-downtime limitations.
- [ ] Keep GitHub Pages publication of the static demo/documentation and add deployment of the
  complete FastAPI application to Render.
- [ ] Trigger the Render deploy hook only from the approved production branch after CI succeeds;
  keep the hook URL in a protected GitHub Actions secret.
- [ ] Add and configure a non-sensitive readiness endpoint for Render health checks.
- [ ] Verify the deployed application and database persistence with a smoke test; document
  configuration, rollback/recovery, and deployment results.
