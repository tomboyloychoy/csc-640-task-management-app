from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Body, Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy import or_, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import close_database, create_database, get_session
from app.migrations import migrate_database
from app.models import Task, User
from app.schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TaskInput,
    TaskResponse,
    TaskUpdateRequest,
    TokenResponse,
    USERNAME_RE,
    UserResponse,
)
from app.security import SECRET_KEY, create_access_token, decode_access_token, hash_password, verify_password

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = REPOSITORY_ROOT / "frontend" / "dist"
DEFAULT_TAGS = ("School", "Work", "House", "Personal", "Other")
security = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


def create_app(database_path: Path | str | None = None) -> FastAPI:
    configured_path = os.getenv("TAMANA_DATABASE_PATH")
    db_path = Path(database_path or configured_path or REPOSITORY_ROOT / "data" / "tamana.db")
    database = create_database(db_path)

    def connect() -> sqlite3.Connection:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize_database() -> None:
        migrate_database(db_path)
        with database.session_factory() as session:
            ensure_admin_account(session)

    def ensure_admin_account(session: Session) -> None:
        admin_username = os.getenv("TAMANA_ADMIN_USERNAME")
        if not admin_username:
            legacy_admin_email = os.getenv("TAMANA_ADMIN_EMAIL")
            if legacy_admin_email:
                admin_username = legacy_admin_email.split("@", 1)[0]
        admin_password = os.getenv("TAMANA_ADMIN_PASSWORD")
        if not admin_username and not admin_password:
            return
        if not admin_username or not admin_password:
            raise ValueError(
                "Both TAMANA_ADMIN_USERNAME and TAMANA_ADMIN_PASSWORD must be configured."
            )
        admin_username = admin_username.strip().lower()
        if not USERNAME_RE.fullmatch(admin_username):
            raise ValueError("TAMANA_ADMIN_USERNAME must be 3-30 letters, numbers, or underscores.")
        if not admin_password.strip() or len(admin_password) < 8:
            raise ValueError("TAMANA_ADMIN_PASSWORD must contain at least 8 characters.")
        display_name = os.getenv("TAMANA_ADMIN_DISPLAY_NAME", "Administrator").strip()
        if not display_name or len(display_name) > 80:
            raise ValueError("TAMANA_ADMIN_DISPLAY_NAME must contain 1-80 characters.")
        existing = session.scalar(select(User).where(User.username == admin_username))
        if existing is None:
            session.add(
                User(
                    username=admin_username,
                    password_hash=hash_password(admin_password),
                    display_name=display_name,
                    is_admin=True,
                    created_at=datetime.now(timezone.utc).isoformat(),
                )
            )
            session.commit()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize_database()
        try:
            yield
        finally:
            close_database(database)

    application = FastAPI(
        title="Tamana",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    application.state.database = database

    @application.exception_handler(RequestValidationError)
    async def validation_error_response(
        _: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        message = exc.errors()[0]["msg"]
        if message.startswith("Value error, "):
            message = message.removeprefix("Value error, ")
        return JSONResponse(status_code=422, content={"detail": message})

    def database_dependency() -> Iterator[Session]:
        yield from get_session(database)

    @application.get("/healthz", include_in_schema=False)
    def healthcheck(session: Session = Depends(database_dependency)) -> dict[str, str]:
        try:
            session.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            logger.error("Readiness database check failed.")
            raise HTTPException(status_code=503, detail="Service unavailable.") from exc
        return {"status": "ok"}

    @application.get("/docs", include_in_schema=False)
    def api_docs() -> HTMLResponse:
        page = get_swagger_ui_html(
            openapi_url=application.openapi_url,
            title=f"{application.title} - API docs",
            swagger_ui_parameters={"supportedSubmitMethods": []},
        )
        html = page.body.decode("utf-8").replace(
            "</head>",
            """
            <style>
              .swagger-ui .auth-wrapper,
              .swagger-ui .authorization__btn {
                display: none !important;
              }
            </style>
            </head>
            """,
        )
        return HTMLResponse(html)

    @application.get("/test-page", include_in_schema=False)
    def browser_test_page() -> HTMLResponse:
        page = REPOSITORY_ROOT / "tests" / "test_page.html"
        return HTMLResponse(page.read_text(encoding="utf-8"))

    def get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(security),
        session: Session = Depends(database_dependency),
    ) -> User:
        if credentials is None or not credentials.scheme.lower() == "bearer":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated.")

        user_id = decode_access_token(credentials.credentials)
        user = session.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token.")
        return user

    def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required.")
        return current_user

    @application.post(
        "/api/auth/register",
        status_code=status.HTTP_201_CREATED,
        response_model=UserResponse,
    )
    def register_user(
        data: RegisterRequest = Body(
            ...,
            openapi_examples={
                "new_user": {
                    "summary": "Register with a username",
                    "value": {
                        "username": "student01",
                        "password": "Secret123!",
                        "display_name": "Student",
                    },
                }
            },
        ),
        session: Session = Depends(database_dependency),
    ) -> UserResponse:
        user = User(
            username=data.username,
            password_hash=hash_password(data.password),
            display_name=data.display_name or data.username,
            is_admin=False,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        session.add(user)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            if "users.username" in str(exc.orig):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="That username is already taken.",
                ) from exc
            raise
        session.refresh(user)
        return UserResponse.model_validate(user)

    @application.post("/api/auth/login", response_model=TokenResponse)
    def login_user(
        data: LoginRequest = Body(
            ...,
            openapi_examples={
                "login": {
                    "summary": "Log in with a username",
                    "value": {"username": "student01", "password": "Secret123!"},
                }
            },
        ),
        session: Session = Depends(database_dependency),
    ) -> TokenResponse:
        user = session.scalar(select(User).where(User.username == data.username))
        if user is None or not verify_password(data.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        return TokenResponse(
            access_token=create_access_token(user.id),
            token_type="bearer",
        )

    @application.get("/api/users/me", response_model=UserResponse)
    def read_user(current_user: User = Depends(get_current_user)) -> UserResponse:
        return UserResponse.model_validate(current_user)

    @application.patch("/api/users/me", response_model=UserResponse)
    def update_user(
        data: ProfileUpdateRequest = Body(
            ...,
            openapi_examples={
                "profile": {
                    "summary": "Update display name",
                    "value": {"display_name": "Student Updated"},
                }
            },
        ),
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
    ) -> UserResponse:
        current_user.display_name = data.display_name
        session.commit()
        session.refresh(current_user)
        return UserResponse.model_validate(current_user)

    @application.get("/api/admin/users", response_model=list[UserResponse])
    def list_users(
        current_user: User = Depends(get_admin_user),
        session: Session = Depends(database_dependency),
    ) -> list[UserResponse]:
        users = session.scalars(select(User).order_by(User.id.asc())).all()
        return [UserResponse.model_validate(user) for user in users]

    @application.get("/api/tasks", response_model=list[TaskResponse])
    def list_tasks(
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
        status_filter: str = "all",
        tag: str | None = None,
        q: str = "",
    ) -> list[TaskResponse]:
        if status_filter not in {"all", "active", "completed"}:
            raise HTTPException(status_code=422, detail="Status filter must be all, active, or completed.")

        query = select(Task).where(Task.user_id == current_user.id)
        if status_filter == "active":
            query = query.where(Task.completed.is_(False))
        elif status_filter == "completed":
            query = query.where(Task.completed.is_(True))
        if tag:
            query = query.where(Task.tag.collate("NOCASE") == tag)
        if q.strip():
            escaped_query = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_query}%"
            query = query.where(
                or_(
                    Task.title.like(pattern, escape="\\"),
                    Task.description.like(pattern, escape="\\"),
                )
            )
        tasks = session.scalars(
            query.order_by(
                Task.completed.asc(),
                Task.due_date.is_(None).asc(),
                Task.due_date.asc(),
                Task.created_at.desc(),
            )
        ).all()
        return [TaskResponse.model_validate(task) for task in tasks]

    @application.get("/api/tags")
    def list_tags(
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
    ) -> list[str]:
        rows = session.scalars(
            select(Task.tag)
            .where(Task.user_id == current_user.id)
            .distinct()
            .order_by(Task.tag.collate("NOCASE"))
        ).all()
        tags = list(DEFAULT_TAGS)
        known = {value.casefold() for value in tags}
        for value in rows:
            if value.casefold() not in known:
                tags.append(value)
                known.add(value.casefold())
        return tags

    @application.post(
        "/api/tasks",
        status_code=status.HTTP_201_CREATED,
        response_model=TaskResponse,
    )
    async def create_task(
        data: TaskInput = Body(
            ...,
            openapi_examples={
                "task": {
                    "summary": "Create a task",
                    "value": {
                        "title": "Test the API",
                        "description": "Created in Swagger UI",
                        "tag": "School",
                        "due_date": "2026-11-20",
                        "priority": "normal",
                    },
                }
            },
        ),
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
    ) -> TaskResponse:
        task = Task(
            user_id=current_user.id,
            title=data.title,
            description=data.description,
            tag=data.tag,
            due_date=data.due_date,
            priority=data.priority,
            completed=False,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        session.add(task)
        session.commit()
        session.refresh(task)
        return TaskResponse.model_validate(task)

    @application.put("/api/tasks/{task_id}", response_model=TaskResponse)
    async def update_task(
        task_id: int,
        data: TaskUpdateRequest = Body(
            ...,
            openapi_examples={
                "updated_task": {
                    "summary": "Update a task",
                    "value": {
                        "title": "Test the API",
                        "description": "Updated in Swagger UI",
                        "tag": "School",
                        "due_date": "2026-11-20",
                        "priority": "normal",
                        "completed": True,
                    },
                }
            },
        ),
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
    ) -> TaskResponse:
        task = session.scalar(
            select(Task).where(Task.id == task_id, Task.user_id == current_user.id)
        )
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        task.title = data.title
        task.description = data.description
        task.tag = data.tag
        task.due_date = data.due_date
        task.priority = data.priority
        task.completed = data.completed
        session.commit()
        session.refresh(task)
        return TaskResponse.model_validate(task)

    @application.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(
        task_id: int,
        current_user: User = Depends(get_current_user),
        session: Session = Depends(database_dependency),
    ) -> None:
        task = session.scalar(
            select(Task).where(Task.id == task_id, Task.user_id == current_user.id)
        )
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        session.delete(task)
        session.commit()

    application.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return application


app = create_app()
