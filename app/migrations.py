from __future__ import annotations

import re
import sqlite3
from pathlib import Path


def username_from_legacy_email(email: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9_]", "_", email.split("@", 1)[0].lower()).strip("_")
    if len(base) < 3:
        base = f"{base}user"
    base = base[:30]
    username = base
    suffix = 2
    while username.casefold() in used:
        suffix_text = f"_{suffix}"
        username = f"{base[:30 - len(suffix_text)]}{suffix_text}"
        suffix += 1
    used.add(username.casefold())
    return username


def migrate_database(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        user_columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
        if not user_columns:
            connection.execute(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    is_admin INTEGER NOT NULL DEFAULT 0
                        CHECK (is_admin IN (0, 1)),
                    created_at TEXT NOT NULL
                )
                """
            )
        elif "username" not in user_columns:
            connection.execute("PRAGMA foreign_keys = OFF")
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                CREATE TABLE users_username_migration (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    is_admin INTEGER NOT NULL DEFAULT 0
                        CHECK (is_admin IN (0, 1)),
                    created_at TEXT NOT NULL
                )
                """
            )
            used: set[str] = set()
            for row in connection.execute(
                "SELECT id, email, password_hash, display_name, is_admin, created_at FROM users ORDER BY id"
            ):
                connection.execute(
                    """
                    INSERT INTO users_username_migration
                        (id, username, password_hash, display_name, is_admin, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["id"],
                        username_from_legacy_email(row["email"], used),
                        row["password_hash"],
                        row["display_name"],
                        row["is_admin"],
                        row["created_at"],
                    ),
                )
            connection.execute("DROP TABLE users")
            connection.execute("ALTER TABLE users_username_migration RENAME TO users")

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                tag TEXT NOT NULL DEFAULT 'Personal',
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'normal'
                    CHECK (priority IN ('low', 'normal', 'high')),
                completed INTEGER NOT NULL DEFAULT 0
                    CHECK (completed IN (0, 1)),
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        task_columns = {row["name"] for row in connection.execute("PRAGMA table_info(tasks)")}
        if "user_id" not in task_columns:
            connection.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)")
        connection.commit()
