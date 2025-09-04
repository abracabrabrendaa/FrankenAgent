"""
Pattern Factory - Centralized pattern mapping and instantiation

This module provides a centralized registry of collaboration patterns and
a factory function for creating pattern instances. This enables config-driven
pattern selection in the unified workflow system.
"""

from typing import Dict, Type, Any
from core.frameworks.autogen.collaboration.patterns.base_pattern import BasePattern
from core.frameworks.autogen.collaboration.patterns.round_robin import RoundRobinPattern
from core.frameworks.autogen.collaboration.patterns.selector import SelectorPattern
from core.frameworks.autogen.collaboration.patterns.swarm import SwarmPattern

# Centralized pattern mapping
PATTERN_MAP: Dict[str, Type[BasePattern]] = {
    "round_robin": RoundRobinPattern,
    "selector": SelectorPattern,
    "swarm": SwarmPattern,
}


def get_pattern(name: str, session_state: Dict[str, Any], **kwargs) -> BasePattern:
    """
    Factory function to create pattern instances.
    
    Args:
        name: Pattern name (must be in PATTERN_MAP)
        session_state: Session state dictionary for the pattern
        **kwargs: Additional configuration for the pattern
        
    Returns:
        BasePattern: Instantiated pattern
        
    Raises:
        ValueError: If pattern name is unknown
    """
    try:
        pattern_cls = PATTERN_MAP[name]
        return pattern_cls(session_state, kwargs)
    except KeyError:
        available_patterns = ", ".join(PATTERN_MAP.keys())
        raise ValueError(f"Unknown pattern '{name}'. Available patterns: {available_patterns}")


def get_pattern_from_config(config: Dict[str, Any], session_state: Dict[str, Any]) -> BasePattern:
    """
    Factory function to create pattern instances from configuration.
    
    Args:
        config: Configuration dictionary containing pattern settings
        session_state: Session state dictionary for the pattern
        
    Returns:
        BasePattern: Instantiated pattern
        
    Raises:
        ValueError: If pattern configuration is invalid
    """
    pattern_type = config.get("pattern_type", "round_robin")
    pattern_config = config.get("pattern_config", {})
    
    return get_pattern(pattern_type, session_state, **pattern_config)


def list_patterns() -> list[str]:
    """
    Get list of available pattern names.
    
    Returns:
        list[str]: List of available pattern names
    """
    return list(PATTERN_MAP.keys())


def pattern_exists(name: str) -> bool:
    """
    Check if a pattern exists.
    
    Args:
        name: Pattern name to check
        
    Returns:
        bool: True if pattern exists, False otherwise
    """
    return name in PATTERN_MAP
