# Task management Stage 2 requirements

## MODIFIED: authenticated task operations

Stage 2 SHALL retain the Stage 1 task-management capabilities while using the selected persistence
and validation layers. Any intentional behavior change SHALL be described and tested explicitly.

### Scenario: list only the authenticated user's tasks

- GIVEN a valid user bearer token
- WHEN the caller sends `GET /api/tasks`
- THEN the response SHALL be HTTP 200
- AND it SHALL contain only tasks owned by that user
- AND it SHALL preserve the task response fields and JSON types, including `user_id` and boolean
  `completed`.

### Scenario: filter and search tasks

- GIVEN the user owns tasks with different statuses, tags, titles, and descriptions
- WHEN the user filters by status or case-insensitive tag, or searches task text
- THEN the results SHALL match the requested criteria
- AND search metacharacters SHALL be treated as literal search text
- AND results SHALL retain the Stage 1 ordering unless Stage 2 explicitly specifies otherwise.

### Scenario: create a task

- GIVEN a valid user bearer token and valid task input
- WHEN the caller sends `POST /api/tasks`
- THEN the response SHALL be HTTP 201
- AND the created task SHALL have a generated ID and creation timestamp
- AND the task SHALL be owned by the authenticated user
- AND the default completion state SHALL be false.

### Scenario: reject invalid task input

- GIVEN a valid user bearer token and invalid task input
- WHEN the caller submits a blank title, invalid due date, unsupported priority, incorrect value
  type, or a value beyond an approved field limit
- THEN the response SHALL be HTTP 422 with a non-empty JSON `detail`
- AND the task SHALL not be persisted.

### Scenario: update an owned task

- GIVEN a valid user bearer token and a task owned by that user
- WHEN the caller sends `PUT /api/tasks/{task_id}` with valid values
- THEN the response SHALL be HTTP 200
- AND the task SHALL retain its ID and owner while the submitted values are updated.

### Scenario: prevent access to another user's task

- GIVEN a valid user bearer token and a task owned by another user
- WHEN the caller attempts to update or delete that task
- THEN the response SHALL be HTTP 404
- AND the task SHALL remain unchanged and undisclosed to the caller.

### Scenario: delete an owned task

- GIVEN a valid user bearer token and a task owned by that user
- WHEN the caller sends `DELETE /api/tasks/{task_id}`
- THEN the response SHALL be HTTP 204 with an empty body
- AND the task SHALL no longer be returned.

### Scenario: handle a missing task

- GIVEN a valid user bearer token and a nonexistent task ID
- WHEN the caller attempts to update or delete the task
- THEN the response SHALL be HTTP 404 with a non-empty JSON `detail`.

### Scenario: require authentication

- GIVEN a caller has no token, a malformed token, or an expired token
- WHEN the caller requests a protected task or tag route
- THEN the response SHALL be HTTP 401
- AND no task data SHALL be disclosed or changed.

## MODIFIED: user-scoped tags

### Scenario: list built-in and in-use custom tags

- GIVEN the authenticated user has tasks with built-in and custom tags
- WHEN the caller sends `GET /api/tags`
- THEN the response SHALL be HTTP 200
- AND it SHALL include the built-in tags `School`, `Work`, `House`, `Personal`, and `Other`
- AND it SHALL include custom tags currently used by that user's tasks.

### Scenario: remove unused custom tag

- GIVEN a custom tag is used by the authenticated user's final task with that tag
- WHEN that task is deleted
- THEN the tag SHALL be absent from that user's subsequent tag listing.

### Scenario: do not disclose another user's custom tags

- GIVEN a custom tag is used only by another user's task
- WHEN the authenticated user lists tags
- THEN that custom tag SHALL not be included in the response.

## ADDED: typed persistence boundary

### Scenario: use validated schemas and isolated sessions

- WHEN task requests are accepted or rejected
- THEN validation SHALL occur at a typed API boundary
- AND each request's database session SHALL be closed after use
- AND failed writes SHALL roll back without leaving partial task state.
