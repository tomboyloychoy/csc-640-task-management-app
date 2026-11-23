from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


@dataclass
class Database:
    engine: Engine
    session_factory: sessionmaker[Session]


def create_database(database_path: Path) -> Database:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )
    return Database(engine=engine, session_factory=sessionmaker(bind=engine, expire_on_commit=False))


def get_session(database: Database) -> Iterator[Session]:
    session = database.session_factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def close_database(database: Database) -> None:
    database.engine.dispose()
