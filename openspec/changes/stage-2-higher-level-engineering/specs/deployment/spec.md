# Continuous integration and deployment Stage 2 requirements

## ADDED: continuous integration

### Scenario: verify proposed changes

- GIVEN a pull request targeting `main` or a push to `main`
- WHEN the CI workflow runs
- THEN it SHALL install dependencies from the repository manifests
- AND run the automated test suite with isolated test databases
- AND report failure when any required quality check fails.

### Scenario: protect production credentials

- GIVEN a pull request from an untrusted branch or contributor
- WHEN its CI workflow runs
- THEN production deployment credentials SHALL not be available to that workflow.

## ADDED: static site publication

### Scenario: publish the static demo and documentation

- GIVEN a successful change to the approved production branch
- WHEN the Pages deployment workflow runs
- THEN it SHALL publish the static frontend demo and project documentation to GitHub Pages.

## ADDED: Python application deployment

### Scenario: deploy the full application using Docker

- GIVEN a successful CI run for the approved production branch and a configured Windows runner
- WHEN the production CD workflow runs
- THEN it SHALL deploy the FastAPI application and its served frontend
- AND it SHALL configure required secrets outside source control
- AND it SHALL use a Docker named volume for SQLite data
- AND the database path SHALL be configurable to point to the volume mount.

### Scenario: trigger production deployment safely

- GIVEN a successful CI run for the approved production branch
- WHEN the optional CD workflow deploys on a self-hosted runner
- THEN it SHALL use production secrets from a protected GitHub environment
- AND it SHALL NOT expose the runner or those secrets to pull-request jobs.

### Scenario: gate deployment on quality checks

- GIVEN a required CI check has failed
- WHEN a deployment is requested
- THEN the production deployment SHALL not proceed.

### Scenario: verify deployed application

- GIVEN a production deployment has completed
- WHEN the deployment smoke check runs
- THEN it SHALL verify application readiness and a representative non-destructive endpoint
- AND report failure if the deployed service is not ready.

### Scenario: check service health

- GIVEN a running Docker application
- WHEN Docker requests the configured readiness endpoint
- THEN the endpoint SHALL return a successful status only when the application and configured
  database are reachable
- AND it SHALL NOT disclose secrets or internal diagnostic details.

## Open deployment decisions

Before optional production deployment, configure a dedicated Windows runner, branch/environment
protection, and production secrets. The app is accessible only on localhost until public HTTPS and
networking are separately designed. Document recovery and verify data across container recreation.
