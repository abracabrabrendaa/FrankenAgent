"""
Collaboration Module - Multi-agent collaboration system

This module provides a complete collaboration system with:
- Pattern-based agent coordination
- Streaming message routing
- Session management
- Configuration-driven setup
"""

from core.frameworks.autogen.collaboration.base import EnhancedCollaborationManager
from core.frameworks.autogen.collaboration.patterns import get_pattern, get_pattern_from_config, list_patterns, pattern_exists
from core.frameworks.autogen.collaboration.config import CollaborationConfig, create_collaboration_config, validate_collaboration_config
from core.frameworks.autogen.collaboration.exceptions import CollaborationError, AgentError, StateError, PatternError
from core.frameworks.autogen.collaboration.constants import (
    PATTERN_TYPE_ROUND_ROBIN, PATTERN_TYPE_SELECTOR, PATTERN_TYPE_SWARM,
    DEFAULT_PATTERN_TYPE, DEFAULT_MAX_TURNS, DEFAULT_MAX_SELECTOR_ATTEMPTS
)

__all__ = [
    # Core collaboration manager
    "EnhancedCollaborationManager",
    
    # Pattern management
    "get_pattern",
    "get_pattern_from_config", 
    "list_patterns",
    "pattern_exists",
    
    # Configuration
    "CollaborationConfig",
    "create_collaboration_config",
    "validate_collaboration_config",
    
    # Exceptions
    "CollaborationError",
    "AgentError", 
    "StateError",
    "PatternError",
    
    # Constants
    "PATTERN_TYPE_ROUND_ROBIN",
    "PATTERN_TYPE_SELECTOR",
    "PATTERN_TYPE_SWARM",
    "DEFAULT_PATTERN_TYPE",
    "DEFAULT_MAX_TURNS",
    "DEFAULT_MAX_SELECTOR_ATTEMPTS",
]
