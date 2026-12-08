---
title: "Tasks"
description: "List, create, update, and delete tasks."
---

Base URL for the Docker application: `http://127.0.0.1:8000`. See the
[getting started guide]({{< relref "getting-started.md" >}}) to start it.

All task endpoints require `Authorization: Bearer <access-token>`. A user can only list, create,
update, or delete their own tasks.

## Task object

Task responses contain these fields:

| Field | Type | Description |
|---|---|---|
| `id` | integer | Database-generated task identifier. |
| `user_id` | integer or `null` | Task owner; legacy unowned records may be null. |
| `title` | string | Required, non-empty after trimming; maximum 160 characters. |
| `description` | string | Optional note; defaults to `""`; maximum 1,000 characters. |
| `tag` | string | Defaults to `"Personal"`; maximum 32 characters. Built-in tags are School, Work, House, Personal, and Other. |
| `due_date` | string or `null` | Optional ISO date in `YYYY-MM-DD` format. |
| `priority` | string | `low`, `normal`, or `high`; defaults to `normal`. |
| `completed` | boolean | Whether the task is complete; defaults to `false` on creation. |
| `created_at` | string | Creation timestamp in UTC ISO 8601 format. |

## List tasks

`GET /api/tasks`

Optional query parameters:

| Parameter | Default | Description |
|---|---|---|
| `status_filter` | `all` | One of `all`, `active`, or `completed`. |
| `tag` | none | Filter by exact tag, case-insensitively. |
| `q` | empty | Search title and description. |

```sh
curl "http://127.0.0.1:8000/api/tasks?status_filter=active&tag=School&q=exam" \
  -H "Authorization: Bearer <access-token>"
```

Returns an array of task objects. The default order is incomplete tasks first, then tasks with earlier due dates, with tasks that have no due date last.

## Create a task

`POST /api/tasks`

Required JSON field: `title`. All other fields are optional.

```sh
curl -X POST "http://127.0.0.1:8000/api/tasks" \
  -H "Authorization: Bearer <access-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Prepare project presentation",
    "description": "Review the slides and practice",
    "tag": "School",
    "due_date": "2026-11-20",
    "priority": "high"
  }'
```

Returns the created task with status `201 Created`.

## Update a task

`PUT /api/tasks/{task_id}`

Send the task fields to update. `title` is required. Omitted `description`, `tag`, `due_date`, and `priority` use their defaults; omitted `completed` is set to `false`.

```sh
curl -X PUT "http://127.0.0.1:8000/api/tasks/1" \
  -H "Authorization: Bearer <access-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Prepare project presentation",
    "description": "Slides reviewed",
    "tag": "School",
    "due_date": "2026-11-20",
    "priority": "normal",
    "completed": true
  }'
```

Returns the updated task with status `200 OK`.

## Delete a task

`DELETE /api/tasks/{task_id}`

```sh
curl -i -X DELETE "http://127.0.0.1:8000/api/tasks/1" \
  -H "Authorization: Bearer <access-token>"
```

Returns `204 No Content` on success.

## Errors

| Status | Meaning |
|---|---|
| `401 Unauthorized` | Missing, invalid, or expired bearer token. |
| `404 Not Found` | The task does not exist or is not owned by the authenticated user. |
| `422 Unprocessable Entity` | Invalid field value, invalid filter, or request body is not a JSON object. |

Error responses have the form `{"detail": "..."}`.
