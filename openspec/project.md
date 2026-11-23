# Tamana OpenSpec Project Context

## Product and stages

Tamana is a task-management application with a FastAPI backend, a SQLite database, and a browser
frontend. Stage 1 is the low-level baseline: it uses parameterized SQL and includes authentication,
authorization, user profiles, administrator access, per-user task ownership, and task management.
Stage 2 is intended to deliver a higher-quality product and engineering workflow, not just swap
database libraries.

The `stage-1` branch is the reference implementation. The current `stage-2` branch is the
development branch. Stage 1 behavior is a comparison baseline; Stage 2 requirements may improve
or change behavior when the change is explicitly specified, reviewed, and verified.

## Stage 1 product behavior

- Public registration and login use usernames and passwords.
- Passwords are stored as bcrypt hashes and are never included in API responses.
- Signed bearer tokens protect user and administrator routes.
- Regular users can read and update their own display name.
- Administrators can list users; ordinary users cannot.
- Tasks are owned by users. A user can only list, update, or delete their own tasks.
- Task fields are `title`, `description`, `tag`, `due_date`, `priority`, `completed`, and
  `created_at`; task records also contain `id` and `user_id`.
- Task listing supports status filtering, case-insensitive tag filtering, escaped text search, and
  a defined ordering.
- The database includes users and tasks. Existing startup migration logic upgrades legacy email
  accounts to usernames and adds task ownership while preserving IDs and data.
- The local FastAPI application serves the frontend and API together.
- The GitHub Pages site is a separate static demo using browser-local storage; it cannot host the
  FastAPI backend or SQLite database.

## Stage 1 API surface

The reference implementation contains these ten routes:

1. `GET /api/tasks` — authenticated user's tasks
2. `POST /api/tasks` — create an authenticated user's task
3. `PUT /api/tasks/{task_id}` — update an owned task
4. `DELETE /api/tasks/{task_id}` — delete an owned task
5. `GET /api/tags` — built-in and in-use custom tags
6. `POST /api/auth/register` — public registration
7. `POST /api/auth/login` — public login and bearer-token issuance
8. `GET /api/users/me` — authenticated profile read
9. `PATCH /api/users/me` — authenticated display-name update
10. `GET /api/admin/users` — administrator-only user listing

Detailed observed behavior and existing tests are in the `stage-1` branch's `tests/acceptance.md`
and test suite. Treat these as evidence about Stage 1, not as permission to silently narrow the
Stage 2 product scope.

## Stage 2 direction

- Use SQLAlchemy for persistence and database session management.
- Use Pydantic for typed request and response schemas.
- Retain and improve the complete application, including authentication, authorization, profile
  management, administrator access, and task ownership.
- Add automated CI quality checks and a CD workflow that publishes the static site and deploys the
  Python application.
- Keep Stage 1 and Stage 2 comparison evidence honest and based on measured results.

## Deployment constraints and decisions

- GitHub Pages can publish the static demo and documentation, but cannot host the Python API.
- The selected Python host for the full application is Render.
- SQLite persistence requires a Render persistent disk mounted at the configured database path.
- The Stage 2 deployment assumes a paid Render web service and persistent disk.
- A Render persistent disk is accessible by one service instance, prevents horizontal scaling, and
  causes brief service downtime during deploys. The project accepts these limitations for this
  Stage 2 plan.
- Configure the production environment and required secrets before implementing deployment
  automation.
- Never expose secrets in source, logs, artifacts, or pull-request deployments.

## Quality and verification expectations

- Use isolated test databases; do not use `data/tamana.db` in automated tests.
- Preserve ownership boundaries, password hashing, token validation, and admin authorization.
- Test database migrations against representative Stage 1 databases and verify that records remain
  available.
- CI must run the project test suite and fail on test failures before production deployment.
- Deployment must be gated on successful CI and should not run with production credentials for
  untrusted pull requests.
