# Authentication and user management Stage 2 requirements

## MODIFIED: registration and login

Stage 2 SHALL retain user registration and bearer-token login from the Stage 1 application.

### Scenario: register a user

- WHEN a caller sends `POST /api/auth/register` with a unique valid username and password
- THEN the response SHALL be HTTP 201
- AND it SHALL include the new user's ID, username, and display name
- AND the password SHALL be stored as a bcrypt hash and SHALL NOT be returned.

### Scenario: validate registration values

- GIVEN a username outside 3-30 ASCII letters, numbers, or underscores, a missing/blank password,
  a password shorter than eight characters, or an invalid display name
- WHEN the caller attempts registration
- THEN the response SHALL be HTTP 422 with a non-empty JSON `detail`
- AND no user SHALL be created.

### Scenario: enforce case-insensitive username uniqueness

- GIVEN a username is already registered
- WHEN another registration uses the same username with different letter casing
- THEN the response SHALL be HTTP 409 with a non-empty JSON `detail`.

### Scenario: log in

- GIVEN a registered user's valid username and password
- WHEN the caller sends `POST /api/auth/login`
- THEN the response SHALL be HTTP 200
- AND it SHALL return a signed bearer access token and bearer token type.

### Scenario: reject invalid credentials

- GIVEN an unknown username or incorrect password
- WHEN the caller attempts login
- THEN the response SHALL be HTTP 401
- AND the response SHALL NOT disclose whether the username exists.

## MODIFIED: authenticated user profile

### Scenario: read own profile

- GIVEN a valid user bearer token
- WHEN the caller sends `GET /api/users/me`
- THEN the response SHALL be HTTP 200 with that user's ID, username, and display name
- AND it SHALL NOT include the password or password hash.

### Scenario: update own profile

- GIVEN a valid user bearer token and a valid non-blank display name of at most 80 characters
- WHEN the caller sends `PATCH /api/users/me`
- THEN the response SHALL be HTTP 200 with the updated display name
- AND the user's ID and username SHALL remain unchanged.

### Scenario: require valid bearer authentication

- GIVEN a caller omits a token, sends a malformed token, or sends an expired token
- WHEN the caller requests a protected user route
- THEN the response SHALL be HTTP 401 with a non-empty JSON `detail`.

## MODIFIED: administrator authorization

### Scenario: administrator lists users

- GIVEN a valid administrator bearer token
- WHEN the caller sends `GET /api/admin/users`
- THEN the response SHALL be HTTP 200 with user profile data
- AND no password or password hash SHALL be included.

### Scenario: deny non-administrator

- GIVEN a valid ordinary user bearer token
- WHEN the caller sends `GET /api/admin/users`
- THEN the response SHALL be HTTP 403 with a non-empty JSON `detail`.

## ADDED: security configuration and persistence

### Scenario: validate token signatures and expiry

- WHEN a protected request presents an invalidly signed or expired token
- THEN the request SHALL be rejected with HTTP 401.

### Scenario: provision an initial administrator

- WHEN initial administrator provisioning is configured for the environment
- THEN credentials SHALL be obtained from environment-managed secrets
- AND production credentials SHALL NOT be committed to source or exposed in CI logs.

### Scenario: migrate legacy user records

- GIVEN a Stage 1 database with legacy email-based user rows and associated tasks
- WHEN the Stage 2 migration is applied
- THEN the Stage 1 username migration behavior SHALL be preserved
- AND user IDs, password hashes, profile data, administrator roles, and task ownership SHALL remain
  intact.
