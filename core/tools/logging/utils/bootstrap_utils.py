"""
Bootstrap utilities for logging system testing and advanced use cases

Simplified version - only provides essential functions for test isolation
and advanced logging initialization.
"""

from core.tools.logging.core.manager import get_logger

def reset_bootstrap_state():
    """
    Reset bootstrap state for testing.
    
    This allows tests to force re-initialization when needed.
    Currently a no-op since the logging system handles this automatically.
    """
    # No-op: The current logging system handles bootstrap state automatically
    # This function is kept for backward compatibility with existing tests
    pass


def ensure_logging_bootstrap():
    """
    Ensure logging is bootstrapped.
    
    Returns the logger instance, ensuring logging is initialized.
    This is kept for advanced use cases and backward compatibility.
    """
    return get_logger() 