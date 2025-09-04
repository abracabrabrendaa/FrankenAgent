"""
Unified Logging System - Auto-initialization module

This module automatically registers the logging plugin and initializes the logger
on import to ensure logging bootstrap happens for all import paths, including
when modules are loaded via runpy.run_module() in tests.
"""

# Logging plugin registration is now handled in bootstrap.py
# to avoid circular imports

# Don't auto-initialize - let tests control initialization
# from .manager import get_logger
# get_logger()

# Export the main logging interface for convenience
from core.tools.logging.core.manager import LoggingManager, get_logger, emit, register_sink, init_logging
from core.tools.logging.utils.bootstrap_utils import ensure_logging_bootstrap, reset_bootstrap_state

__all__ = [
    "LoggingManager",
    "get_logger", 
    "emit",
    "register_sink",
    "init_logging",
    "ensure_logging_bootstrap",  # For advanced use cases
    "reset_bootstrap_state"      # For testing
] 