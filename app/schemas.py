from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


class RegisterRequest(BaseModel):
    username: str = Field(strict=True)
    password: str = Field(strict=True)
    display_name: str | None = Field(default=None, strict=True)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        value = value.strip()
        if not USERNAME_RE.fullmatch(value):
            raise ValueError(
                "Username must be 3-30 characters using only letters, numbers, or underscores."
            )
        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A password is required.")
        if len(value) < 8:
            raise ValueError("Passwords must be at least 8 characters long.")
        return value

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Display name must be text.")
        display_name = value.strip()
        if not display_name:
            raise ValueError("Display name cannot be blank.")
        if len(display_name) > 80:
            raise ValueError("Display names must be 80 characters or fewer.")
        return display_name


class LoginRequest(BaseModel):
    username: str = Field(strict=True)
    password: str = Field(strict=True)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        value = value.strip()
        if not USERNAME_RE.fullmatch(value):
            raise ValueError(
                "Username must be 3-30 characters using only letters, numbers, or underscores."
            )
        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A password is required.")
        if len(value) < 8:
            raise ValueError("Passwords must be at least 8 characters long.")
        return value


class ProfileUpdateRequest(BaseModel):
    display_name: str = Field(strict=True)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        display_name = value.strip()
        if not display_name:
            raise ValueError("Display name cannot be blank.")
        if len(display_name) > 80:
            raise ValueError("Display names must be 80 characters or fewer.")
        return display_name


class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class TaskInput(BaseModel):
    title: str = Field(strict=True)
    description: str = Field(default="", strict=True)
    tag: str = Field(default="Personal", strict=True)
    due_date: str | None = Field(default=None, strict=True)
    priority: Literal["low", "normal", "high"] = "normal"

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("A task title is required.")
        if len(title) > 160:
            raise ValueError("Task titles must be 160 characters or fewer.")
        return title

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        if len(value) > 1000:
            raise ValueError("Descriptions must be 1,000 characters or fewer.")
        return value.strip()

    @field_validator("tag")
    @classmethod
    def normalize_tag(cls, value: str) -> str:
        tag = value.strip() or "Personal"
        if len(tag) > 32:
            raise ValueError("Tags must be 32 characters or fewer.")
        return tag

    @field_validator("due_date", mode="before")
    @classmethod
    def normalize_due_date(cls, value: object) -> str | None:
        if value is None or value == "":
            return None
        if not isinstance(value, str):
            raise ValueError("Due date must be a date.")
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Due date must use YYYY-MM-DD format.") from exc
        return value


class TaskUpdateRequest(TaskInput):
    completed: bool = Field(default=False, strict=True)


class TaskResponse(BaseModel):
    id: int
    user_id: int | None
    title: str
    description: str
    tag: str
    due_date: str | None
    priority: str
    completed: bool
    created_at: str

    model_config = ConfigDict(from_attributes=True)
