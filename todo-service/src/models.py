"""Pydantic models for the ToDo service.

The request models use ``extra="forbid"`` so unknown / server-generated fields
(``id``, ``created_at``, ...) supplied by a client are rejected rather than
blindly persisted — closing off mass-assignment style vulnerabilities.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from .config import (
    MAX_DESCRIPTION_LEN,
    MAX_TAG_LEN,
    MAX_TAGS,
    MAX_TITLE_LEN,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    return str(uuid4())


class TodoCreate(BaseModel):
    """Payload accepted by ``POST /v1/todos``.

    Only client-owned fields are accepted; ``id`` and ``created_at`` are
    server-generated and forbidden here.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    title: str = Field(..., min_length=1, max_length=MAX_TITLE_LEN)
    description: Optional[str] = Field(default=None, max_length=MAX_DESCRIPTION_LEN)
    # Strict so a client cannot smuggle a truthy string ("yes"/"1") past the
    # schema; only a real JSON boolean is accepted.
    completed: StrictBool = Field(default=False)
    tags: Optional[List[str]] = Field(default=None, max_length=MAX_TAGS)

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, v: str) -> str:
        if v is None or v.strip() == "":
            raise ValueError("title must be a non-empty string")
        return v

    @field_validator("tags")
    @classmethod
    def _validate_tags(cls, tags: Optional[List[str]]) -> Optional[List[str]]:
        if tags is None:
            return None
        cleaned: List[str] = []
        for tag in tags:
            if not isinstance(tag, str):
                raise ValueError("each tag must be a string")
            if len(tag) > MAX_TAG_LEN:
                raise ValueError(f"tag exceeds maximum length of {MAX_TAG_LEN}")
            cleaned.append(tag)
        return cleaned


class Todo(BaseModel):
    """A stored / returned ToDo item (the public response shape)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=_new_id)
    title: str
    description: Optional[str] = None
    completed: bool = False
    tags: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=_utc_now_iso)

    @classmethod
    def from_create(cls, payload: TodoCreate, tags: List[str] = []) -> "Todo":
        if payload.tags:
            tags.extend(payload.tags)
        return cls(
            title=payload.title,
            description=payload.description,
            completed=payload.completed,
            tags=tags,
        )


class TodoList(BaseModel):
    """Paginated collection response for list and search endpoints."""

    model_config = ConfigDict(extra="forbid")

    items: List[Todo]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    """The consistent error envelope returned for every failure."""

    model_config = ConfigDict(extra="forbid")

    error: str
    message: str
