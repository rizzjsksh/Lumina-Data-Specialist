"""
Platform Capability Registry.

Central registry for all platform capabilities with plan-based access control.
Configuration-driven to enable new capabilities without code changes.
"""

from .registry import CapabilityRegistry, get_capability_registry
from .models import Capability, CapabilityCategory, PlanTier
from .supervisor_integration import (
    SupervisorCapabilityGate,
    CapabilityGateResult,
    get_supervisor_capability_gate,
)

__all__ = [
    "CapabilityRegistry",
    "get_capability_registry",
    "Capability",
    "CapabilityCategory",
    "PlanTier",
    "SupervisorCapabilityGate",
    "CapabilityGateResult",
    "get_supervisor_capability_gate",
]