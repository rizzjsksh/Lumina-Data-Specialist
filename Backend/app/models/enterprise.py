"""Enterprise models for audit logging, API keys, usage metrics, billing, and AI provider config.

These models extend the core platform with enterprise-grade features.
All tables include organization_id for multi-tenant isolation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    JSON,
    DECIMAL,
    ForeignKey,
    Index,
    String,
    Text,
    Enum as SQLEnum,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.models import Organization, User


class AuditAction(str, Enum):
    """Types of auditable actions."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    MFA_ENABLE = "mfa_enable"
    MFA_DISABLE = "mfa_disable"
    API_KEY_CREATE = "api_key_create"
    API_KEY_REVOKE = "api_key_revoke"
    ORG_CREATE = "org_create"
    ORG_UPDATE = "org_update"
    USER_INVITE = "user_invite"
    USER_REMOVE = "user_remove"
    ROLE_CHANGE = "role_change"
    SETTINGS_CHANGE = "settings_change"
    FILE_UPLOAD = "file_upload"
    FILE_DOWNLOAD = "file_download"
    FILE_DELETE = "file_delete"
    REPORT_GENERATE = "report_generate"
    CHAT_QUERY = "chat_query"
    DATA_EXPORT = "data_export"


class BillingEventType(str, Enum):
    """Types of billing events."""
    SUBSCRIPTION_CREATED = "subscription_created"
    SUBSCRIPTION_UPDATED = "subscription_updated"
    SUBSCRIPTION_CANCELLED = "subscription_cancelled"
    SUBSCRIPTION_RESUMED = "subscription_resumed"
    PAYMENT_SUCCEEDED = "payment_succeeded"
    PAYMENT_FAILED = "payment_failed"
    INVOICE_CREATED = "invoice_created"
    INVOICE_PAID = "invoice_paid"
    CREDIT_ADDED = "credit_added"
    CREDIT_CONSUMED = "credit_consumed"
    USAGE_RECORDED = "usage_recorded"
    PLAN_CHANGED = "plan_changed"
    TRIAL_STARTED = "trial_started"
    TRIAL_ENDED = "trial_ended"


class AIProvider(str, Enum):
    """Supported AI providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    NVIDIA = "nvidia"
    LOCAL = "local"
    AZURE_OPENAI = "azure_openai"
    AWS_BEDROCK = "aws_bedrock"


# =====================================================================
# Audit Log - Immutable record of all sensitive operations
# =====================================================================

class AuditLog(Base, UUIDMixin, TimestampMixin):
    """Immutable audit log for security and compliance.
    
    Records who did what, when, and with what outcome.
    Never modified after creation - append-only.
    """
    
    __tablename__ = "audit_logs"
    
    # Organization context (required for RLS)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Actor
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    
    # Action details
    action: Mapped[AuditAction] = mapped_column(
        SQLEnum(AuditAction, native_enum=False),
        nullable=False,
        index=True,
    )
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True)
    
    # Changes (for UPDATE actions)
    old_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    new_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # Request context
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv6 max 45 chars
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    
    # Outcome
    success: Mapped[bool] = mapped_column(default=True, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Additional metadata
    metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="audit_logs")
    user: Mapped["User | None"] = relationship(back_populates="audit_logs")
    
    # Indexes
    __table_args__ = (
        Index("ix_audit_logs_org_created", "organization_id", "created_at"),
        Index("ix_audit_logs_user_created", "user_id", "created_at"),
        Index("ix_audit_logs_action_created", "action", "created_at"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
    )


# =====================================================================
# API Keys - Programmatic access with scoped permissions
# =====================================================================

class APIKey(Base, UUIDMixin, TimestampMixin):
    """API keys for programmatic access.
    
    Keys are hashed with bcrypt before storage. Only the prefix is stored
    for identification. Keys can have granular permissions/scopes.
    """
    
    __tablename__ = "api_keys"
    
    # Organization context
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Creator
    created_by_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    
    # Key identification (first 8 chars of raw key)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    
    # Hashed key (bcrypt)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Permissions/scopes
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    
    # Expiration
    expires_at: Mapped[datetime | None] = mapped_column(nullable=True, index=True)
    
    # Usage tracking
    last_used_at: Mapped[datetime | None] = mapped_column(nullable=True)
    usage_count: Mapped[int] = mapped_column(default=0, nullable=False)
    
    # Revocation
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)
    revoked_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="api_keys")
    created_by: Mapped["User"] = relationship(back_populates="created_api_keys", foreign_keys=[created_by_id])
    revoked_by: Mapped["User | None"] = relationship(foreign_keys=[revoked_by_id])
    
    # Indexes
    __table_args__ = (
        Index("ix_api_keys_org_active", "organization_id", "revoked_at"),
        Index("ix_api_keys_expires", "expires_at"),
    )


# =====================================================================
# Usage Metrics - Aggregated usage for billing and quotas
# =====================================================================

class UsageMetric(Base, UUIDMixin, TimestampMixin):
    """Aggregated usage metrics for billing and quota enforcement.
    
    Records are rolled up periodically (hourly/daily) from raw events.
    """
    
    __tablename__ = "usage_metrics"
    
    # Organization context
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Metric identification
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    metric_category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # api, storage, compute, ai
    
    # Time period
    period_start: Mapped[datetime] = mapped_column(nullable=False, index=True)
    period_end: Mapped[datetime] = mapped_column(nullable=False)
    
    # Aggregated values
    count: Mapped[int] = mapped_column(default=0, nullable=False)
    sum_value: Mapped[Decimal] = mapped_column(DECIMAL(20, 6), default=Decimal("0"), nullable=False)
    min_value: Mapped[Decimal | None] = mapped_column(DECIMAL(20, 6), nullable=True)
    max_value: Mapped[Decimal | None] = mapped_column(DECIMAL(20, 6), nullable=True)
    
    # Dimensions (for multi-dimensional queries)
    dimensions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="usage_metrics")
    
    # Indexes
    __table_args__ = (
        Index("ix_usage_metrics_org_period", "organization_id", "period_start", "period_end"),
        Index("ix_usage_metrics_name_period", "metric_name", "period_start"),
        Index("ix_usage_metrics_unique", "organization_id", "metric_name", "period_start", "period_end", unique=True),
    )


# =====================================================================
# Billing Events - Subscription and payment lifecycle
# =====================================================================

class BillingEvent(Base, UUIDMixin, TimestampMixin):
    """Billing event log for subscription lifecycle and payments.
    
    Captures all billing-relevant events for audit and reconciliation.
    """
    
    __tablename__ = "billing_events"
    
    # Organization context
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Event details
    event_type: Mapped[BillingEventType] = mapped_column(
        SQLEnum(BillingEventType, native_enum=False),
        nullable=False,
        index=True,
    )
    
    # Financials
    amount_cents: Mapped[int] = mapped_column(default=0, nullable=False)  # Positive = charge, negative = credit
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    
    # External references
    stripe_event_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_invoice_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Metadata
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    
    # Status
    processed: Mapped[bool] = mapped_column(default=False, nullable=False, index=True)
    processed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="billing_events")
    
    # Indexes
    __table_args__ = (
        Index("ix_billing_events_org_created", "organization_id", "created_at"),
        Index("ix_billing_events_type_processed", "event_type", "processed"),
        Index("ix_billing_events_stripe", "stripe_event_id"),
    )


# =====================================================================
# AI Provider Configuration - Org-level LLM provider settings
# =====================================================================

class AIProviderConfig(Base, UUIDMixin, TimestampMixin):
    """Organization-level AI provider configuration.
    
    Stores encrypted credentials and default model preferences.
    Supports multiple providers with fallback logic.
    """
    
    __tablename__ = "ai_provider_configs"
    
    # Organization context
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Provider
    provider: Mapped[AIProvider] = mapped_column(
        SQLEnum(AIProvider, native_enum=False),
        nullable=False,
    )
    
    # Configuration (encrypted credentials stored separately in production)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    api_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)  # Encrypted with org key
    api_base: Mapped[str | None] = mapped_column(String(255), nullable=True)
    organization_id_external: Mapped[str | None] = mapped_column(String(100), nullable=True)  # For Azure/OpenAI org
    
    # Parameters
    temperature: Mapped[float] = mapped_column(default=0.0, nullable=False)
    max_tokens: Mapped[int | None] = mapped_column(nullable=True)
    timeout_seconds: Mapped[int] = mapped_column(default=30, nullable=False)
    
    # Priority for routing (lower = higher priority)
    priority: Mapped[int] = mapped_column(default=100, nullable=False)
    
    # Status
    is_default: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    
    # Validation
    last_validated_at: Mapped[datetime | None] = mapped_column(nullable=True)
    validation_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="ai_provider_configs")
    
    # Constraints
    __table_args__ = (
        Index("ix_ai_provider_configs_org_provider", "organization_id", "provider", unique=True),
        Index("ix_ai_provider_configs_org_default", "organization_id", "is_default"),
    )


# Update the Organization model to include relationships
# This is done in models.py but we need to import the enterprise models there