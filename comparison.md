# Stage 1 and Stage 2 comparison

Stage 1 implements the API with FastAPI, SQLite, and parameterized SQL. Database schema changes,
row conversion, validation, and query construction are handled directly in the application.
Stage 2 uses SQLAlchemy models and request-scoped sessions for user and task persistence, Pydantic
schemas for API inputs and outputs, and OpenSpec to record requirements and design decisions.
Both implementations support username-based authentication and user-owned tasks.

The higher-level tools centralize some recurring work: SQLAlchemy maps records and manages sessions;
Pydantic validates typed requests and structures responses; Docker Compose builds and starts the
application with a persistent SQLite volume; React structures the growing browser interface into
components; and GitHub Actions is configured to run checks and
publish the Hugo documentation. These tools do not remove the need to understand SQL, authorization,
validation rules, or deployment behavior. Developers still maintain explicit schema migrations,
review query behavior, write and interpret tests, protect signing keys, back up SQLite, and configure
GitHub and any self-hosted runner.

The tools introduce costs as well as benefits. SQLAlchemy adds session and transaction lifecycle
complexity, Pydantic introduces schema dependencies, React requires a Node.js build, and Docker requires an installed, running
engine and careful handling of persistent volumes. The automated deployment is optional and its
real runner configuration remains unverified. The static Pages demo does not host the API.

On 2026-12-06, the same unchanged acceptance suite passed **11 tests** against each implementation
using isolated temporary databases. See [acceptance criteria and results](tests/acceptance.md) for
the revisions, command, and expected behavior. The Docker acceptance run and HTTP/persistence checks
also passed for the current working tree. These observations cover the exercised cases only; no
development-time, defect-rate, or overall quality improvement was measured.
