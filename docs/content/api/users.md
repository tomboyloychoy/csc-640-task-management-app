---
title: "Authentication and users"
description: "Register, sign in, manage a profile, and list users."
---

Use the local API at `http://127.0.0.1:8000`. Usernames contain 3-30 ASCII letters, numbers,
or underscores; passwords require at least eight characters. Profile responses contain `id`,
`username`, and `display_name`, never passwords or password hashes.

## Register and sign in

`POST /api/auth/register` accepts `username`, `password`, and optional `display_name`. It returns
the user profile with status `201`. Duplicate usernames return `409`; invalid input returns `422`.

```sh
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"student01","password":"ExamplePassword123!","display_name":"Student"}'
```

`POST /api/auth/login` accepts `username` and `password`, and returns `200` with
`{"access_token":"...","token_type":"bearer"}`. Incorrect credentials return `401`.

```sh
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"student01","password":"ExamplePassword123!"}'
```

## Profile and administration

Send `Authorization: Bearer <access-token>` with these requests:

| Method and path | Behavior |
|---|---|
| `GET /api/users/me` | Return the authenticated user's profile (`200`). |
| `PATCH /api/users/me` | Update `display_name` with a non-blank string of up to 80 characters (`200`; invalid input `422`). |
| `GET /api/admin/users` | List user profiles as an administrator (`200`); non-admins receive `403`. |

Protected endpoints return `401` for missing, invalid, or expired tokens. Errors contain a non-empty
`detail` field. Configure an administrator using both `TAMANA_ADMIN_USERNAME` and
`TAMANA_ADMIN_PASSWORD`; never commit real credentials.
