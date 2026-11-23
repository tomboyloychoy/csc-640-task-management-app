# Stage 2 implementation design

## Application architecture

Keep FastAPI as the application/API framework. Use SQLAlchemy for database models, engine,
request-scoped sessions, transactions, and queries. Use Pydantic models for the API input and output
boundaries. Keep the local full-stack application serving its frontend and API together unless an
approved deployment design requires otherwise.

The GitHub Pages site remains a static demo and documentation publication. It does not host the
Python API or persist server-side SQLite data.

## Persistence and migration

Map both existing tables:

- `users`: `id`, unique case-insensitive `username`, `password_hash`, `display_name`, `is_admin`,
  and `created_at`.
- `tasks`: `id`, nullable `user_id`, `title`, `description`, `tag`, `due_date`, `priority`,
  `completed`, and `created_at`.

Preserve the Stage 1 constraints and query-relevant indexes. Nullable task ownership is intentional
for legacy tasks created before user accounts existed. User task queries must be scoped by the
authenticated user's ID.

Use an application-scoped SQLAlchemy engine and session factory, configured to support a caller
provided SQLite database path in tests. Provide request-scoped sessions with deterministic close
and rollback behavior. Initialize resources through application lifecycle handling.
The production database path must be configurable so it can point to Render's persistent disk,
while local/test defaults remain convenient and isolated.

Handle the Stage 1 migration paths explicitly. In particular, preserve the existing conversion of
legacy email-based user rows to usernames, including user IDs, password hashes, profile values,
admin roles, and task ownership; preserve pre-authentication tasks as unowned rather than assigning
them arbitrarily. Test migrations using copied/temporary databases. Do not rely on `create_all()` to
perform schema upgrades.

## API schemas and security

Define typed request and response schemas for registration, login, profile changes, user outputs,
task create/update, and task outputs. Keep password hashes and signing secrets out of response
schemas.

Maintain the Stage 1 security behavior while improving its structure:

- Hash passwords with bcrypt; never persist or log plaintext passwords.
- Sign and validate bearer tokens using configured secrets and expiration.
- Require authenticated users for profile and task/tag routes.
- Require administrator authorization for user listing.
- Scope each task read/update/delete operation to its owner and avoid disclosing another user's
  task.
- Source signing keys, token settings, and initial admin provisioning from environment
  configuration, with safe deployment configuration and no committed production secrets.

Validation constraints should be derived from observed Stage 1 behavior and the approved Stage 2
requirements. Do not assume the current API behavior is immutable: document any intentional change
and add corresponding tests before implementation.

## Task query behavior

Retain and test the behavior of task listing: `all`/`active`/`completed` status filtering,
case-insensitive tag filtering, escaped title/description search, and ordering by completion, due
date, and creation time. Return built-in tags and custom tags used by the current authenticated
user's tasks. Removing a user's last task with a custom tag removes that tag from their tag list.

## CI/CD and deployment

Add GitHub Actions CI for relevant pull requests and pushes to `stage-2` and `main`. CI must install from the project
manifests, run the automated test suite against isolated temporary databases, and fail on errors.
Add any justified static checks to the same quality gate.

Production CD must run only from `main` after successful CI. Keep static Pages publishing and the
Python application deployment distinct because they have different runtimes. Trigger the Render
deployment through its deploy hook after CI succeeds; store the hook URL as a protected GitHub
Actions secret and never expose it to pull-request jobs. Configure a Render persistent disk at the
environment-configured database path. Render persistent disks require a paid web service.
Render documents that a persistent disk can be attached to only one service instance, prevents
horizontal scaling, and prevents zero-downtime deploys. These limitations are accepted for this
Stage 2 plan; changing the database or hosting approach would require revising the specification.

Implement a non-sensitive readiness endpoint for Render HTTP health checks. It should confirm that
the app can respond and the configured database is reachable without revealing internal details.
Configure Render to use this endpoint for service health checks. Verify the deployed service after
the deploy hook starts a deployment.

The Render account, disk mount path, production secrets, and deployment environment still need to
be configured before production deployment.

## Verification

- Run the same applicable authentication, authorization, profile, task, and tag tests against
  Stage 1 and Stage 2; isolate each run's database.
- Test missing, malformed, invalid, and expired tokens, role checks, and cross-user task isolation.
- Test clean database creation, each supported migration path, and preservation of records.
- Test transaction rollback and session cleanup after failures.
- Verify CI blocks deployment on failed checks and that deployment is limited to the approved
  branch/environment.
- Record observed results separately from expected benefits.
