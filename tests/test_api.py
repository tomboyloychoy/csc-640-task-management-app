import sqlite3
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database import close_database, create_database, get_session
from app.migrations import migrate_database
from app.main import SECRET_KEY, create_app
from app.models import Task


def test_configured_database_path_and_explicit_override(tmp_path, monkeypatch):
    configured = tmp_path / "configured" / "database.db"
    override = tmp_path / "override.db"
    monkeypatch.setenv("TAMANA_DATABASE_PATH", str(configured))

    with TestClient(create_app()) as client:
        assert client.get("/healthz").json() == {"status": "ok"}
    with TestClient(create_app(override)):
        pass

    assert configured.is_file()
    assert override.is_file()


def test_healthcheck_hides_database_errors(tmp_path, monkeypatch):
    with TestClient(create_app(tmp_path / "health.db")) as client:
        def fail_execute(*args, **kwargs):
            raise OperationalError("private query", {}, Exception("private database detail"))

        monkeypatch.setattr(Session, "execute", fail_execute)
        response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json() == {"detail": "Service unavailable."}
    assert "private" not in response.text


def test_api_docs_include_json_request_examples(tmp_path):
    schema = create_app(tmp_path / "schema.db").openapi()
    request_paths = {
        "/api/auth/register": "post",
        "/api/auth/login": "post",
        "/api/users/me": "patch",
        "/api/tasks": "post",
        "/api/tasks/{task_id}": "put",
    }

    for path, method in request_paths.items():
        request_body = schema["paths"][path][method]["requestBody"]
        assert request_body["content"]["application/json"]["examples"]


def test_docs_page_uses_read_only_swagger_ui(tmp_path):
    with TestClient(create_app(tmp_path / "docs.db")) as client:
        response = client.get("/docs")

    assert response.status_code == 200
    assert "swagger-ui" in response.text
    assert "supportedSubmitMethods" in response.text
    assert "[]" in response.text
    assert ".authorization__btn" in response.text


def test_browser_test_page_is_available(tmp_path):
    with TestClient(create_app(tmp_path / "test-page.db")) as client:
        response = client.get("/test-page")

    assert response.status_code == 200
    assert "Tamana API Browser Test" in response.text
    assert "/api/admin/users" in response.text


def test_legacy_database_migrates_user_id_and_preserves_tasks(tmp_path):
    db_path = tmp_path / "legacy.db"
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                tag TEXT NOT NULL DEFAULT 'Personal',
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'normal',
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO tasks (title, description, tag, created_at)
            VALUES ('Legacy task', 'Keep this task', 'Work', '2026-11-15T00:00:00+00:00')
            """
        )

    with TestClient(create_app(db_path)):
        pass

    with sqlite3.connect(db_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}
        indexes = {row[1] for row in connection.execute("PRAGMA index_list(tasks)")}
        task = connection.execute(
            "SELECT title, user_id FROM tasks WHERE id = 1"
        ).fetchone()

    assert "user_id" in columns
    assert "idx_tasks_user_id" in indexes
    assert task == ("Legacy task", None)


def test_legacy_email_accounts_migrate_to_usernames_and_keep_tasks(tmp_path):
    db_path = tmp_path / "legacy-users.db"
    bcrypt_hash = bcrypt.hashpw(b"secret123", bcrypt.gensalt()).decode("utf-8")
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO users (id, email, password_hash, display_name, is_admin, created_at)
            VALUES (1, 'alice@example.com', ?, 'Alice', 1, '2026-11-15T00:00:00+00:00')
            """,
            (bcrypt_hash,),
        )
        connection.execute(
            """
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                tag TEXT NOT NULL DEFAULT 'Personal',
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'normal',
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        connection.execute(
            """
            INSERT INTO tasks (id, user_id, title, created_at)
            VALUES (5, 1, 'Keep my task', '2026-11-15T00:00:00+00:00')
            """
        )

    with TestClient(create_app(db_path)) as client:
        token = _token(client, "alice", "secret123")
        headers = {"Authorization": f"Bearer {token}"}
        profile = client.get("/api/users/me", headers=headers)
        tasks = client.get("/api/tasks", headers=headers)
        admin_users = client.get("/api/admin/users", headers=headers)

    assert profile.status_code == 200
    assert profile.json()["username"] == "alice"
    assert "email" not in profile.json()
    assert admin_users.status_code == 200
    assert tasks.status_code == 200
    assert tasks.json()[0]["id"] == 5
    assert tasks.json()[0]["user_id"] == 1
    with sqlite3.connect(db_path) as connection:
        migrated_user = connection.execute(
            "SELECT password_hash, display_name, is_admin FROM users WHERE id = 1"
        ).fetchone()
    assert migrated_user[0] == bcrypt_hash
    assert migrated_user[1:] == ("Alice", 1)


def _token(client, username, password):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_auth_and_task_lifecycle(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(db_path)
    with TestClient(app) as client:
        register = client.post(
            "/api/auth/register",
            json={"username": "alice", "password": "secret123", "display_name": "Alice"},
        )
        assert register.status_code == 201
        user = register.json()
        assert user["username"] == "alice"
        assert "email" not in user
        assert "password" not in user
        assert user["display_name"] == "Alice"

        token = _token(client, "alice", "secret123")
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/api/users/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["username"] == "alice"

        task = client.post(
            "/api/tasks",
            headers=headers,
            json={
                "title": "Finish the quality report",
                "description": "Review the test results",
                "tag": "Research",
                "due_date": "2026-11-12",
                "priority": "high",
            },
        )
        assert task.status_code == 201
        created = task.json()
        assert created["completed"] is False
        assert created["tag"] == "Research"
        assert created["user_id"] == me.json()["id"]

        assert "Research" in client.get("/api/tags", headers=headers).json()
        assert client.get("/api/tasks", headers=headers, params={"tag": "research"}).json()[0]["id"] == created["id"]
        assert client.get("/api/tasks", headers=headers, params={"q": "quality"}).json()[0]["id"] == created["id"]

        updated = client.put(
            f"/api/tasks/{created['id']}",
            headers=headers,
            json={**created, "title": "Submit the quality report", "completed": True},
        )
        assert updated.status_code == 200
        assert updated.json()["completed"] is True
        assert client.get("/api/tasks", headers=headers, params={"status_filter": "active"}).json() == []
        assert len(client.get("/api/tasks", headers=headers, params={"status_filter": "completed"}).json()) == 1

        patched = client.patch("/api/users/me", headers=headers, json={"display_name": "Alice Updated"})
        assert patched.status_code == 200
        assert patched.json()["display_name"] == "Alice Updated"

        assert client.delete(f"/api/tasks/{created['id']}", headers=headers).status_code == 204
        assert client.delete(f"/api/tasks/{created['id']}", headers=headers).status_code == 404
        assert "Research" not in client.get("/api/tags", headers=headers).json()


def test_authentication_and_admin_controls(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(db_path)
    with TestClient(app) as client:
        client.post("/api/auth/register", json={"username": "alice", "password": "secret123", "display_name": "Alice"})
        client.post("/api/auth/register", json={"username": "bob", "password": "secret123", "display_name": "Bob"})

        alice_token = _token(client, "alice", "secret123")
        bob_token = _token(client, "bob", "secret123")
        alice_headers = {"Authorization": f"Bearer {alice_token}"}
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        assert client.get("/api/tasks", headers=alice_headers).status_code == 200
        assert client.get("/api/tasks", headers={}).status_code == 401
        assert client.get("/api/tasks", headers={"Authorization": "Bearer not-a-valid-token"}).status_code == 401
        with sqlite3.connect(db_path) as connection:
            connection.execute(
                "INSERT INTO users (username, password_hash, display_name, is_admin, created_at) VALUES (?, ?, ?, 1, ?)",
                (
                    "admin",
                    bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8"),
                    "Administrator",
                    "2026-11-15T00:00:00+00:00",
                ),
            )
            connection.commit()

        admin_token = _token(client, "admin", "admin123")
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        assert client.get("/api/admin/users", headers=admin_headers).status_code == 200
        assert client.get("/api/admin/users", headers=alice_headers).status_code == 403

        user_list = client.get("/api/admin/users", headers=admin_headers).json()
        assert any(entry["username"] == "alice" for entry in user_list)
        assert all("email" not in entry for entry in user_list)
        assert all("password" not in entry for entry in user_list)


def test_invalid_inputs_are_rejected(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        assert client.post("/api/auth/register", json={"username": "ab", "password": "secret123"}).status_code == 422
        assert client.post("/api/auth/register", json={"username": "validuser", "password": "short"}).status_code == 422

        register = client.post("/api/auth/register", json={"username": "firstuser", "password": "secret123", "display_name": "First"})
        assert register.status_code == 201
        duplicate = client.post("/api/auth/register", json={"username": "FIRSTUSER", "password": "secret123", "display_name": "First"})
        assert duplicate.status_code == 409

        login = client.post("/api/auth/login", json={"username": "firstuser", "password": "wrongpass"})
        assert login.status_code == 401

        token = _token(client, "firstuser", "secret123")
        headers = {"Authorization": f"Bearer {token}"}
        invalid_patch = client.patch("/api/users/me", headers=headers, json={"display_name": " "})
        assert invalid_patch.status_code == 422


def test_typed_schemas_enforce_boundaries_without_echoing_credentials(tmp_path):
    db_path = tmp_path / "schema-boundaries.db"
    with TestClient(create_app(db_path)) as client:
        invalid_registration = client.post(
            "/api/auth/register",
            json={
                "username": "validuser",
                "password": "do-not-echo-this",
                "display_name": "x" * 81,
            },
        )
        assert invalid_registration.status_code == 422
        assert invalid_registration.json()["detail"]
        assert "do-not-echo-this" not in invalid_registration.text

        invalid_username_type = client.post(
            "/api/auth/register",
            json={"username": 12345, "password": "secret123"},
        )
        assert invalid_username_type.status_code == 422

        register = client.post(
            "/api/auth/register",
            json={
                "username": "boundaryuser",
                "password": "secret123",
                "display_name": "n" * 80,
            },
        )
        assert register.status_code == 201
        assert len(register.json()["display_name"]) == 80

        token = _token(client, "boundaryuser", "secret123")
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post(
            "/api/tasks",
            headers=headers,
            json={"title": "x" * 161},
        ).status_code == 422
        assert client.post(
            "/api/tasks",
            headers=headers,
            json={"title": 123},
        ).status_code == 422
        assert client.post(
            "/api/tasks",
            headers=headers,
            json={"title": "Invalid priority", "priority": "urgent"},
        ).status_code == 422
        assert client.put(
            "/api/tasks/1",
            headers=headers,
            json={"title": "Invalid completed", "completed": "false"},
        ).status_code == 422
        max_title = client.post(
            "/api/tasks",
            headers=headers,
            json={"title": "x" * 160},
        )
        assert max_title.status_code == 201
        assert len(max_title.json()["title"]) == 160

        with sqlite3.connect(db_path) as connection:
            assert connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_user_and_admin_outputs_never_expose_password_hashes(tmp_path):
    db_path = tmp_path / "redaction.db"
    with TestClient(create_app(db_path)) as client:
        registration = client.post(
            "/api/auth/register",
            json={"username": "alice", "password": "secret123", "display_name": "Alice"},
        )
        assert registration.status_code == 201
        with sqlite3.connect(db_path) as connection:
            password_hash = connection.execute(
                "SELECT password_hash FROM users WHERE username = 'alice'"
            ).fetchone()[0]
            connection.execute(
                "UPDATE users SET is_admin = 1 WHERE username = 'alice'"
            )
            connection.commit()

        headers = {"Authorization": f"Bearer {_token(client, 'alice', 'secret123')}"}
        profile = client.get("/api/users/me", headers=headers)
        admin_users = client.get("/api/admin/users", headers=headers)

    assert profile.status_code == 200
    assert admin_users.status_code == 200
    assert password_hash not in profile.text
    assert password_hash not in admin_users.text
    assert "password_hash" not in profile.json()
    assert all("password_hash" not in user for user in admin_users.json())


def test_expired_tokens_and_user_isolation(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as client:
        client.post(
            "/api/auth/register",
            json={"username": "alice", "password": "secret123", "display_name": "Alice"},
        )
        client.post(
            "/api/auth/register",
            json={"username": "bob", "password": "secret123", "display_name": "Bob"},
        )

        expired_token = jwt.encode(
            {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
            SECRET_KEY,
            algorithm="HS256",
        )
        expired_headers = {"Authorization": f"Bearer {expired_token}"}

        assert client.get("/api/tasks", headers=expired_headers).status_code == 401
        assert client.get("/api/users/me", headers=expired_headers).status_code == 401
        assert client.post(
            "/api/tasks",
            headers=expired_headers,
            json={"title": "Should not create", "tag": "Work", "priority": "normal"},
        ).status_code == 401

        alice_token = _token(client, "alice", "secret123")
        bob_token = _token(client, "bob", "secret123")
        alice_headers = {"Authorization": f"Bearer {alice_token}"}
        bob_headers = {"Authorization": f"Bearer {bob_token}"}

        created = client.post(
            "/api/tasks",
            headers=alice_headers,
            json={
                "title": "Finish the quality report",
                "description": "Review the test results",
                "tag": "Research",
                "due_date": "2026-11-12",
                "priority": "high",
            },
        )
        assert created.status_code == 201
        task_id = created.json()["id"]

        assert client.get("/api/tasks", headers=bob_headers).json() == []
        assert "Research" not in client.get("/api/tags", headers=bob_headers).json()
        assert client.put(
            f"/api/tasks/{task_id}",
            headers=bob_headers,
            json={"title": "Hacked task", "description": "Nope", "tag": "Other", "priority": "low"},
        ).status_code == 404
        assert client.delete(f"/api/tasks/{task_id}", headers=bob_headers).status_code == 404

        alice_after = client.get("/api/tasks", headers=alice_headers).json()
        assert len(alice_after) == 1
        assert alice_after[0]["id"] == task_id


def test_task_queries_preserve_filters_ordering_and_close_sessions(tmp_path):
    app = create_app(tmp_path / "sqlalchemy-tasks.db")
    engine = app.state.database.engine
    sql_records = []
    checkouts = []
    checkins = []

    def record_sql(connection, cursor, statement, parameters, context, executemany):
        sql_records.append((statement, parameters))

    def record_checkout(*args):
        checkouts.append(args)

    def record_checkin(*args):
        checkins.append(args)

    event.listen(engine, "before_cursor_execute", record_sql)
    event.listen(engine, "checkout", record_checkout)
    event.listen(engine, "checkin", record_checkin)

    try:
        with TestClient(app) as client:
            assert client.post(
                "/api/auth/register",
                json={"username": "queryuser", "password": "secret123"},
            ).status_code == 201
            headers = {"Authorization": f"Bearer {_token(client, 'queryuser', 'secret123')}"}

            def create_task(title, due_date, tag="Research"):
                response = client.post(
                    "/api/tasks",
                    headers=headers,
                    json={"title": title, "due_date": due_date, "tag": tag},
                )
                assert response.status_code == 201
                return response.json()

            create_task("later due", "2026-12-03")
            create_task("literal 100%_target", "2026-12-02")
            create_task("wildcard 100abctarget", "2026-12-01", tag="Other")
            completed = create_task("completed task", "2026-11-30")
            updated = client.put(
                f"/api/tasks/{completed['id']}",
                headers=headers,
                json={
                    "title": completed["title"],
                    "description": completed["description"],
                    "tag": completed["tag"],
                    "due_date": completed["due_date"],
                    "priority": completed["priority"],
                    "completed": True,
                },
            )
            assert updated.status_code == 200
            create_task("no due date", None)

            tasks = client.get("/api/tasks", headers=headers).json()
            assert [task["title"] for task in tasks] == [
                "wildcard 100abctarget",
                "literal 100%_target",
                "later due",
                "no due date",
                "completed task",
            ]
            assert [
                task["title"]
                for task in client.get("/api/tasks", headers=headers, params={"q": "%_"}).json()
            ] == ["literal 100%_target"]
            assert [
                task["title"]
                for task in client.get(
                    "/api/tasks",
                    headers=headers,
                    params={
                        "status_filter": "active",
                        "tag": "research",
                        "q": "literal",
                    },
                ).json()
            ] == ["literal 100%_target"]
            assert client.get(
                "/api/tasks",
                headers=headers,
                params={"q": "no matching task"},
            ).json() == []
            assert len(
                client.get("/api/tasks", headers=headers, params={"tag": "research"}).json()
            ) == 4
            assert [task["title"] for task in client.get(
                "/api/tasks",
                headers=headers,
                params={"status_filter": "active"},
            ).json()] == [
                "wildcard 100abctarget",
                "literal 100%_target",
                "later due",
                "no due date",
            ]

        assert checkouts
        assert len(checkouts) == len(checkins)
    finally:
        event.remove(engine, "before_cursor_execute", record_sql)
        event.remove(engine, "checkout", record_checkout)
        event.remove(engine, "checkin", record_checkin)

    statements = [statement.lower() for statement, _ in sql_records]
    assert any("from users" in statement and "where users.username = ?" in statement for statement in statements)
    assert any(
        "from tasks" in statement
        and "where tasks.user_id = ?" in statement
        and "order by tasks.completed asc" in statement
        and "tasks.due_date is null asc" in statement
        for statement in statements
    )
    assert any(
        "tasks.title like ?" in statement and "escape" in statement
        for statement in statements
    )
    search_parameters = [
        parameter
        for statement, parameters in sql_records
        if "tasks.title like ?" in statement.lower()
        for parameter in parameters
        if isinstance(parameter, str)
    ]
    assert any("%\\%\\_%" in parameter for parameter in search_parameters)


def test_request_session_rolls_back_failed_transaction(tmp_path):
    db_path = tmp_path / "rollback.db"
    database = create_database(db_path)
    migrate_database(db_path)
    session_generator = get_session(database)
    session = next(session_generator)

    session.add(
        Task(
            title="must roll back",
            description="",
            tag="Work",
            due_date=None,
            priority="normal",
            completed=False,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
    )
    session.flush()

    with pytest.raises(RuntimeError, match="simulated request failure"):
        session_generator.throw(RuntimeError("simulated request failure"))

    try:
        with database.session_factory() as verification_session:
            persisted = verification_session.scalar(
                select(Task).where(Task.title == "must roll back")
            )
            assert persisted is None
    finally:
        close_database(database)
