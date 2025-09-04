"""
HITL Module - Modular Human-in-the-Loop integration

This module provides a clean, modular approach to HITL functionality:
- wrapper.py: Thin orchestrator
- runtime.py: Runtime config accessor
- payload.py: Pure payload builder
- decisions.py: Edit application + v2 normalization
- rules_resolver.py: JSONLogic-driven config resolver
"""

from .runtime import get_runtime_hitl_config
from .payload import build_hitl_payload
from .decisions import apply_human_edits
from .rules_resolver import resolve_hitl_config_via_rules

__all__ = [
    "get_runtime_hitl_config", 
    "build_hitl_payload",
    "apply_human_edits",
    "resolve_hitl_config_via_rules"
]
