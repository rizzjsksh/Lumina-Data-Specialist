"""SQLAlchemy ORM models.

These map to PostgreSQL tables and are the source of truth for the database
schema (via Alembic migrations). All multi-tenant tables carry an
``organization_id`` foreign key to enforce isolation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDMixin


# --------------------------------------------------------------------------- #
# Organizations
# --------------------------------------------------------------------------- #


class Organization(UUIDMixin, TimestampMixin, Base):
    """Represents a tenant in the multi-tenant system."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    plan: Mapped[str] = mapped_column(String(50), default="starter")

    # --- Platform & Licensing Fields ---
    # Enabled/disabled capabilities (overrides plan defaults)
    enabled_capabilities: Mapped[list[str]] = mapped_column(JSON, default=list)
    disabled_capabilities: Mapped[list[str]] = mapped_column(JSON, default=list)

    # AI Provider Preferences
    ai_provider_preferences: Mapped[dict] = mapped_column(JSON, default=dict)
    default_llm_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    default_llm_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Memory Backend
    memory_backend: Mapped[str] = mapped_column(String(50), default="in_memory")

    # Preferred Connectors
    preferred_connectors: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Security Settings
    security_settings: Mapped[dict] = mapped_column(JSON, default=dict)

    # Branding
    branding: Mapped[dict] = mapped_column(JSON, default=dict)

    # Localization
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    locale: Mapped[str] = mapped_column(String(10), default="en-US")

    # Retention Policy
    retention_policy: Mapped[dict] = mapped_column(JSON, default=dict)

    # License Metadata
    license_status: Mapped[str] = mapped_column(String(50), default="trial")
    trial_ends_at: Mapped[datetime | None] = mapped_column(nullable=True)
    subscription_ends_at: Mapped[datetime | None] = mapped_column(nullable=True)
    billing_cycle: Mapped[str] = mapped_column(String(20), default="monthly")
    seats: Mapped[int] = mapped_column(default=1)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    users: Mapped[list["User"]] = relationship(  # noqa: F821
        back_populates="organization", cascade="all, delete-orphan"
    )

    def get_effective_capabilities(self, registry, plan_tier) -> list[str]:
        """Get effective capabilities considering plan and overrides."""
        from app.platform.capabilities.models import PlanTier

        # Get plan capabilities
        plan_capabilities = registry.get_capabilities_for_plan(plan_tier)
        cap_ids = {c.id for c in plan_capabilities if c.enabled}

        # Apply org-level enabled overrides
        cap_ids.update(self.enabled_capabilities)

        # Apply org-level disabled overrides
        cap_ids.difference_update(self.disabled_capabilities)

        return list(cap_ids)


# --------------------------------------------------------------------------- #
# Users
# --------------------------------------------------------------------------- #


class User(UUIDMixin, TimestampMixin, Base):
    """An end-user account, always scoped to a single organization."""

    __tablename__ = "users"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="member")

    # Platform fields
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)
    last_active_at: Mapped[datetime | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)

    organization: Mapped["Organization"] = relationship(  # noqa: F821
        back_populates="users"
    )


# --------------------------------------------------------------------------- #
# Chat sessions & messages
# --------------------------------------------------------------------------- #


class ChatSession(UUIDMixin, TimestampMixin, Base):
    """A conversational session between a user and the AI agent."""

    __tablename__ = "chat_sessions"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), default="New conversation")

    # Platform fields
    # NOTE: SQLAlchemy reserves the `metadata` attribute for table MetaData,
    # so the Python attribute is renamed while keeping the DB column name.
    session_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    agent_config: Mapped[dict] = mapped_column(JSON, default=dict)

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(UUIDMixin, TimestampMixin, Base):
    """An individual message within a chat session."""

    __tablename__ = "chat_messages"

    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Platform fields
    # NOTE: `metadata` is reserved by SQLAlchemy's declarative API; keep the
    # DB column name `metadata` but expose it via a non-conflicting attribute.
    message_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    tool_calls: Mapped[list[dict]] = mapped_column(JSON, default=list)
    citations: Mapped[list[dict]] = mapped_column(JSON, default=list)

    session: Mapped["ChatSession"] = relationship(back_populates="messages")


# --------------------------------------------------------------------------- #
# Files & reports
# --------------------------------------------------------------------------- #


class File(UUIDMixin, TimestampMixin, Base):
    """Upload metadata for files belonging to an organization."""

    __tablename__ = "files"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(default=0)

    # Platform fields
    status: Mapped[str] = mapped_column(String(50), default="uploaded")
    # NOTE: `metadata` is reserved by SQLAlchemy's declarative API; keep the
    # DB column name `metadata` but expose it via a non-conflicting attribute.
    file_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_files_org_user", "organization_id", "user_id"),
    )


class Report(UUIDMixin, TimestampMixin, Base):
    """A generated analysis report for an organization."""

    __tablename__ = "reports"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft")

    # Platform fields
    # NOTE: `metadata` is reserved by SQLAlchemy's declarative API; keep the
    # DB column name `metadata` but expose it via a non-conflicting attribute.
    report_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    schedule: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    recipients: Mapped[list[str]] = mapped_column(JSON, default=list)


# --------------------------------------------------------------------------- #
# Enterprise Tables
# --------------------------------------------------------------------------- #


class AuditLog(UUIDMixin, TimestampMixin, Base):
    """Immutable audit trail for security and compliance."""

    __tablename__ = "audit_logs"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    
    old_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    new_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    # Additional context
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    severity: Mapped[str] = mapped_column(String(20), default="info")  # info, warning, error, critical

    __table_args__ = (
        Index("ix_audit_logs_org_action", "organization_id", "action"),
        Index("ix_audit_logs_org_resource", "organization_id", "resource_type", "resource_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )


class APIKey(UUIDMixin, TimestampMixin, Base):
    """API keys for programmatic access with scopes."""

    __tablename__ = "api_keys"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # bcrypt hash
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False)  # First 8 chars for display
    
    # Scopes/permissions
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list)
    
    # Expiry and usage
    expires_at: Mapped[datetime | None] = mapped_column(nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)
    
    # Metadata
    created_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    meta: Mapped[dict] = mapped_column(JSON, default=dict)

    __table_args__ = (
        Index("ix_api_keys_org_active", "organization_id", "revoked_at"),
    )


class UsageMetric(UUIDMixin, TimestampMixin, Base):
    """Aggregated usage metrics for billing and quotas."""

    __tablename__ = "usage_metrics"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    value: Mapped[int] = mapped_column(default=0)
    
    # Time period
    period_start: Mapped[datetime] = mapped_column(nullable=False, index=True)
    period_end: Mapped[datetime] = mapped_column(nullable=False)
    
    # Dimensions for granular tracking
    dimensions: Mapped[dict] = mapped_column(JSON, default=dict)
    
    meta: Mapped[dict] = mapped_column(JSON, default=dict)

    __table_args__ = (
        Index("ix_usage_metrics_org_period", "organization_id", "period_start", "period_end"),
        Index("ix_usage_metrics_org_name_period", "organization_id", "metric_name", "period_start"),
    )


class BillingEvent(UUIDMixin, TimestampMixin, Base):
    """Billing events for subscription lifecycle (no Stripe implementation yet)."""

    __tablename__ = "billing_events"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # subscription_created, subscription_updated, subscription_cancelled
    # invoice_created, invoice_paid, invoice_failed
    # trial_started, trial_ended, plan_changed
    
    amount_cents: Mapped[int | None] = mapped_column(nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    
    # External references (e.g., Stripe event ID)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    
    # Details
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)

    __table_args__ = (
        Index("ix_billing_events_org_type", "organization_id", "event_type"),
        Index("ix_billing_events_external", "external_id"),
    )


class AIProviderConfig(UUIDMixin, TimestampMixin, Base):
    """Organization-level AI provider configuration."""

    __tablename__ = "ai_provider_configs"

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)  # openai, anthropic, gemini, nemotron, local
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Encrypted credentials (encrypted at rest)
    encrypted_credentials: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Default models
    default_chat_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    default_embedding_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    # Configuration
    is_default: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    
    # Usage limits
    monthly_token_limit: Mapped[int | None] = mapped_column(nullable=True)
    monthly_cost_limit_cents: Mapped[int | None] = mapped_column(nullable=True)
    
    meta: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    __table_args__ = (
        Index("ix_ai_provider_config_org_default", "organization_id", "is_default"),
    )