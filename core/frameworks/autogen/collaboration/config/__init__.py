"""
Collaboration Configuration Module

This module provides the lean configuration system for collaboration patterns,
leveraging our existing Pydantic validation infrastructure.
"""

from core.frameworks.autogen.collaboration.config.collaboration_config import (
    CollaborationConfig,
    RoundRobinConfig,
    SelectorConfig,
    SwarmConfig,
    create_collaboration_config,
    validate_collaboration_config,
    EXAMPLE_CONFIGS,
    DEFAULT_SELECTOR_PROMPT
)

__all__ = [
    "CollaborationConfig",
    "RoundRobinConfig", 
    "SelectorConfig",
    "SwarmConfig",
    "create_collaboration_config",
    "validate_collaboration_config",
    "EXAMPLE_CONFIGS",
    "DEFAULT_SELECTOR_PROMPT"
] 