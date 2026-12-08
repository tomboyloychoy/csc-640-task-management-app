---
title: "Tags"
description: "List built-in and task-created tags."
---

Use the API at `http://127.0.0.1:8000` after starting the Docker application.

## List tags

`GET /api/tags`

Requires `Authorization: Bearer <access-token>`. Returns an array of tag names. It always includes
the built-in tags `School`, `Work`, `House`, `Personal`, and `Other`, plus custom tag values
currently used by the authenticated user's tasks.

```sh
curl "http://127.0.0.1:8000/api/tags" \
  -H "Authorization: Bearer <access-token>"
```

Tags are created implicitly when a task is created or updated with a tag value. There is no separate
tag creation or deletion endpoint; a custom tag disappears from a user's returned list when none of
that user's tasks use it.
