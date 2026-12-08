---
marp: true
theme: default
paginate: true
size: 16:9
title: "Tamana: Stage 1 to Stage 2"
description: "How the project progressed from a low-level implementation to a more maintainable and reproducible product."
---

# Tamana: Stage 1 to Stage 2

## From a working baseline to higher-quality engineering

CSC 640 Software Quality | HW4

---

# The goal of the two stages

Stage 1 established the product contract: what the task-management API must do.

Stage 2 kept that behavior and improved how the product is structured, tested, documented,
packaged, and delivered.

**The goal was not to replace working behavior. It was to make that behavior easier to maintain and
reproduce.**

---

# Stage 1: a functional, lower-level baseline

The first stage delivered the core product:

- Ten API endpoints for registration, login, profiles, tasks, tags, and administration
- Bearer authentication and user-owned tasks
- SQLite persistence
- A browser-based task-management experience
- Acceptance tests with observable HTTP status and response expectations

Stage 1 was useful and testable. Its lower-level implementation left more engineering work manual.

---

# Stage 1: where quality was harder to sustain

- Database access, row mapping, validation, and route behavior were implemented more directly.
- Schema changes and persistence concerns required more hand-managed code.
- The browser interface was less modular as it grew.
- Developers had to install compatible Python and frontend tooling on each machine.
- Reproducing setup and test results depended more on each developer's environment.

**The main concern was change and setup risk, not missing product features.**

---

# Stage 2: plan translated into implementation

The Stage 2 plan targeted:

1. SQLAlchemy models and clearer database/session handling
2. Pydantic request and response schemas
3. Preserving the Stage 1 API, authentication, and SQLite data
4. Running the same acceptance tests and comparing both implementations
5. Using OpenSpec to record requirements, design, and implementation tasks

The implementation milestones are visible in the commit history. Plan vs Actual dates remain in
`plan/HW4_plan_stage2.md` and Canvas for the project team to complete.

---

# OpenSpec supports AI-assisted development

OpenSpec gives developers and AI assistants shared, written context before code changes:

- **Project context:** the Stage 1 baseline, API, security, and deployment constraints.
- **Proposal and design:** the purpose, scope, and technical decisions for Stage 2.
- **Specifications:** observable requirements and scenarios for tasks, authentication, and deployment.
- **Tasks:** a checklist for implementing and verifying the change in manageable steps.

For example, the authentication spec describes valid login and rejected credentials, helping an
assistant identify behavior to preserve and tests to consider.

**OpenSpec guides the assistant; developers still review the code and run the tests.** Its efficiency
benefit has not been measured.

---

# Architecture: what changed

| Area | Stage 1 | Stage 2 |
|---|---|---|
| API framework | FastAPI | FastAPI, preserving the contract |
| Persistence | Direct SQLite queries and manual row handling | SQLAlchemy models and request-scoped sessions |
| API validation | Hand-managed validation | Typed Pydantic request/response schemas |
| Schema changes | Direct, manually coordinated changes | Explicit SQLite migrations with compatibility checks |
| Browser UI | Simpler browser implementation | React components and Vite build |
| Delivery | More host setup steps | Docker image, Compose, and CI automation |

---

# A more maintainable backend

Stage 2 adds reusable structures around the same API:

- SQLAlchemy maps users and tasks and centralizes session lifecycle.
- Pydantic schemas define input and output shapes.
- Authentication dependencies keep bearer-token checks consistent.
- Explicit migrations preserve supported SQLite data as the schema evolves.
- OpenSpec files record project requirements, design choices, and implementation tasks.
- Tests continue to check ownership, validation, and response behavior.

These tools reduce repeated low-level work; they do not remove the need to review SQL, authorization,
transactions, or migration behavior.

---

# The interface can grow more cleanly

The Stage 2 frontend was refactored with React and Vite:

- UI responsibilities are separated into components.
- The application build is reproducible with the checked-in npm lockfile.
- Browser tests exercise registration, login, task interactions, and the static demo.
- GitHub Pages serves the static demo; it does not host the FastAPI backend.

The refactor adds a frontend build step, which Docker and CI automate.

---

# The contract stayed the same

Stage 2 preserves the ten Stage 1 endpoints and expected authorization behavior:

- Missing, malformed, and expired tokens are rejected.
- Users can only access their own tasks.
- Invalid inputs return clear client errors.
- Passwords and password hashes are not included in responses.
- Task, profile, tag, and administrator workflows remain available.

The shared acceptance suite checks both versions against the same assertions.

---

# Test evidence

The recorded shared acceptance results are:

| Implementation | Result |
|---|---:|
| Stage 1 | 11 passed |
| Stage 2 | 11 passed |

Run the API acceptance suite in Docker from the repository root:

```bash
docker build --target acceptance --tag tamana-acceptance .
docker run --rm tamana-acceptance
```

The full CI workflow additionally runs browser tests and isolated container HTTP and persistence
checks. A passing suite is evidence for its cases, not proof of defect-free software.

---

# Docker reduces setup-related risk

Docker standardizes the application runtime and packages the frontend build:

- The backend uses the Python 3.12 image; the frontend build uses Node.js 22.
- The application and acceptance tests run in defined container environments.
- Compose keeps backend SQLite data in a named persistent volume.
- New users do not need to install Python or Node.js on the host to run the app or the documented
  Docker acceptance tests.

This improves setup consistency and reduces failures caused by different host versions or
dependency installations. **It is not evidence of faster application response time.**

---

# A simpler documented path for new users

The README now describes a Docker-only setup:

1. Create `.env` from `.env.example`.
2. Generate a signing key using Docker and set `TAMANA_SECRET_KEY`.
3. Run `docker compose up --build --detach --wait` (or `bash setup.sh`).
4. Run the isolated API acceptance image when tests are needed.

The setup script waits for readiness. The named database volume survives normal container stops;
`docker compose down --volumes` would delete it.

---

# Commit history shows the progression

- **Nov 23 - `085267a`:** SQLAlchemy persistence and database migrations introduced.
- **Nov 25 - `7dcd0d2`:** Typed authentication schemas and SQLAlchemy user routes added.
- **Nov 28 - `d3ebb2f`:** Task-tag operations migrated and checked against the Stage 1 API.
- **Dec 1 - `386a1aa`:** Stage 2 setup documentation expanded.
- **Dec 6 - `5609269`, `57a3bb6`:** Docker CI/CD and React frontend work added.
- **Dec 8 - `7b63d54`:** README and documentation aligned to Docker-only setup.


---

# Automation helps, but some work stays manual

### Automated in Stage 2

- Frontend build and Python test execution in CI
- Docker image and Compose validation
- Hugo documentation and GitHub Pages publication
- Repeatable app startup and readiness checks

### Still requires engineering judgment

- Reviewing authorization, database queries, and migrations
- Protecting signing keys and preserving backups
- Testing backup recovery and accessibility
- Configuring and verifying GitHub Pages and any self-hosted deployment

---

# What improved, and what remains

### Improvements

- More explicit data models and API schemas
- Better separation of frontend responsibilities
- More repeatable setup and test environments
- Shared acceptance evidence that Stage 1 behavior is preserved
- Automated checks and documentation publication

### Remaining limits

- Accessibility and representative performance measurements remain to be verified.
- Backup restoration and migration-failure recovery need separate testing.
- The optional self-hosted production deployment has not been verified on a configured runner.

---

# Conclusion

Stage 1 proved the product behavior with a lower-level implementation.

Stage 2 builds on that baseline with clearer structure, typed boundaries, repeatable Docker setup,
and automated verification.

**The result is a more maintainable and reproducible product foundation—not a claim that every
quality risk has been eliminated.**

---

# Project evidence

- Stage 2 plan: [plan/HW4_plan_stage2.md](../plan/HW4_plan_stage2.md)
- Setup and test instructions: [README.md](../README.md)
- Shared acceptance cases and results: [tests/acceptance.md](../tests/acceptance.md)
- Stage comparison: [comparison.md](../comparison.md)
- OpenSpec project context and changes: [openspec/](../openspec/)
- Stage 2 implementation: `app/`, `frontend/`, `Dockerfile`, `compose.yaml`

---
