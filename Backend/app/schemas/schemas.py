"""Pydantic v2 schemas (request/response DTOs).

Kept separate from ORM models so the API contract can evolve independently of
the database schema.
"""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


T = TypeVar("T")


# --------------------------------------------------------------------------- #
# Base
# --------------------------------------------------------------------------- #


class ORMBase(BaseModel):
    """Common config for schemas that read from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------- #
# Pagination
# --------------------------------------------------------------------------- #


class Page(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""

    items: list[T]
    total: int
    page: int = 1
    page_size: int = 50


class PageParams(BaseModel):
    """Standard pagination query params."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)


# --------------------------------------------------------------------------- #
# Health & version
# --------------------------------------------------------------------------- #


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    environment: str


class VersionResponse(BaseModel):
    name: str
    version: str


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfile(BaseModel):
    """User profile returned by /auth/me endpoint."""
    id: UUID
    email: str
    organization_id: UUID
    role: str
    plan: str
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str = Field(..., examples=["user@example.com"])
    password: str = Field(..., min_length=8, max_length=72)


class RegisterRequest(BaseModel):
    email: str = Field(..., examples=["user@example.com"])
    password: str = Field(..., min_length=8, max_length=72)
    full_name: str = Field(..., min_length=1, max_length=255)


# --------------------------------------------------------------------------- #
# Organizations
# --------------------------------------------------------------------------- #


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    plan: str = Field(default="free")


class OrganizationUpdate(BaseModel):
    name: str | None = None
    plan: str | None = None


class OrganizationOut(ORMBase):
    id: UUID
    name: str
    slug: str
    plan: str
    created_at: datetime


# --------------------------------------------------------------------------- #
# Chat
# --------------------------------------------------------------------------- #


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    role: str = Field(default="user")


class ChatMessageOut(ORMBase):
    id: UUID
    session_id: UUID
    role: str
    content: str
    created_at: datetime


class ChatSessionCreate(BaseModel):
    title: str = Field(default="New conversation")


class ChatSessionOut(ORMBase):
    id: UUID
    organization_id: UUID
    user_id: UUID
    title: str
    created_at: datetime


# --------------------------------------------------------------------------- #
# Files
# --------------------------------------------------------------------------- #


class FileOut(ORMBase):
    id: UUID
    organization_id: UUID
    filename: str
    content_type: str
    size_bytes: int
    created_at: datetime


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #


class ReportOut(ORMBase):
    id: UUID
    organization_id: UUID
    title: str
    content: str | None
    status: str
    created_at: datetime


class ReportCreate(BaseModel):
    title: str = Field(..., min_length=1)


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #


class DashboardSummary(BaseModel):
    organization_id: UUID
    total_sessions: int = 0
    total_files: int = 0
    total_reports: int = 0
    total_users: int = 0


# --------------------------------------------------------------------------- #
# Tools (LLM agent tools)
# --------------------------------------------------------------------------- #


class ToolInfo(BaseModel):
    name: str
    description: str
    enabled: bool = True
