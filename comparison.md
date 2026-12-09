# Stage 1 and Stage 2 comparison

Stage 1 established a working task manager using FastAPI, SQLite, and parameterized SQL.
Database queries, row conversion, and much of the request validation were handled directly in the
application. Stage 2 retains the ten API endpoints, authentication, and user-owned tasks while
introducing SQLAlchemy, Pydantic, React, Docker, and automated CI/CD.

**Backend design.** SQLAlchemy models define users and tasks in one place, and request-scoped
sessions centralize database access and transaction handling. Pydantic schemas make input and
output expectations explicit and validate typed requests. OpenSpec records requirements and
design decisions.
React separates the frontend into an authentication screen, task dialog, and workspace, with API
requests handled separately.

**Setup and delivery.** Stage 1 requires a local Python environment and dependency installation.
Stage 2's Docker image packages the application, Python dependencies, and built frontend, so
reviewers and deployers do not need to configure Python or Node.js locally. Docker Compose and
`setup.sh` build and start the application, wait for readiness, and use a named volume
for SQLite data. GitHub Actions builds the
frontend, runs tests, verifies the Docker application and persistence, and publishes the tested
static demo and Hugo documentation after successful checks.

**Evidence and limits.** On 2026-12-06, the same unchanged acceptance suite passed **11 tests**
against each stage using isolated temporary databases, supporting preservation of the tested
behavior. See the [acceptance criteria and comparison results](tests/acceptance.md). On
2026-12-08, the [Docker acceptance run](tests/results/latest.txt) passed 11 tests, and the
[main CI run](https://github.com/tomboyloychoy/csc-640-task-management-app/actions/runs/48174923505)
passed the test and Pages jobs, including container HTTP and persistence checks. The acceptance
suite runs in a separate container using temporary databases; the HTTP checks exercise the running
Compose application separately. These results support the stated cases, not complete correctness.

The benefits come with costs: SQLAlchemy adds session and transaction complexity, Pydantic adds
schema dependencies, React requires a build, and Docker requires a running engine and careful
volume management. Developers must still maintain and test migrations, review authorization and
queries, manage secrets, and back up and restore SQLite data. GitHub Pages hosts only the static demo and
documentation, not the API. Stage 2 adds automated build, test, container verification, and
publication steps while preserving the behaviors exercised by the shared acceptance tests.
