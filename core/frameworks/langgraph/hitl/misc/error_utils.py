"""
HITL Error Utilities - Centralized error handling for HITL operations

Provides consistent error handling patterns that integrate with the existing
logging system and follow the project's fail-fast philosophy.
"""

from typing import Dict, Any
from core.tools.logging.core.manager import get_logger

logger = get_logger()


def handle_hitl_error(kind: str, context: Dict[str, Any], exception: Exception):
    """
    Emit a structured error event, then re-raise the original exception.
    Guards against None or non-Exception inputs.
    
    Args:
        kind: Error type (e.g., "checkpoint_validation", "response_validation")
        context: Additional context for the error
        exception: The exception that occurred
        
    Raises:
        TypeError: If exception is None or not a BaseException instance
        The original exception: Re-raised after logging and emitting
    """
    # 1. Validate exception argument
    if exception is None:
        raise TypeError("handle_hitl_error: exception must be provided")
    if not isinstance(exception, BaseException):
        raise TypeError("handle_hitl_error: exception must be an Exception instance")

    # 2. Emit structured error event
    logger.emit(
        "hitl_error",
        error_kind=kind,
        message=str(exception),
        **context
    )
    
    # 3. Re-raise to satisfy fail-fast and test expectations
    raise exception


def handle_hitl_warning(warning_type: str, context: Dict[str, Any], message: str) -> None:
    """
    Emit a structured warning event for HITL operations.
    
    Args:
        warning_type: Type of warning (e.g., "timeout", "fallback")
        context: Additional context for the warning
        message: Warning message
    """
    logger.emit(
        "hitl_warning",
        warning_kind=warning_type,
        message=message,
        **context
    )


def handle_checkpoint_error(error: Exception, checkpoint_id: str, fallback_enabled: bool = True) -> Dict[str, Any]:
    """
    Handle checkpoint-related errors with fallback logic.
    
    Args:
        error: The exception that occurred
        checkpoint_id: Checkpoint identifier
        fallback_enabled: Whether fallback is enabled
        
    Returns:
        Dict with validation result and fallback info
    """
    context = {
        "checkpoint_id": checkpoint_id,
        "fallback_enabled": fallback_enabled
    }
    
    # Emit the error
    handle_hitl_error("checkpoint_validation", context, error)
    
    return {
        "valid": False,
        "fallback": fallback_enabled,
        "error": str(error)
    }


def handle_response_validation_error(error: Exception, response_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle response validation errors.
    
    Args:
        error: The exception that occurred
        response_data: The response data that failed validation
        
    Returns:
        Dict with validation result
    """
    context = {"response_data": response_data}
    
    # Emit the error
    handle_hitl_error("response_validation", context, error)
    
    return {"valid": False, "error": str(error)}


def handle_timeout_error(operation: str, timeout_seconds: int, retry_count: int, max_retries: int) -> Dict[str, Any]:
    """
    Handle timeout errors with retry tracking.
    
    Args:
        operation: Name of the operation that timed out
        timeout_seconds: Timeout duration in seconds
        retry_count: Current retry attempt
        max_retries: Maximum number of retries
        
    Returns:
        Dict with timeout result
    """
    context = {
        "operation": operation,
        "timeout_seconds": timeout_seconds,
        "retry_count": retry_count,
        "max_retries": max_retries
    }
    
    # Emit as warning (timeouts are expected in some cases)
    handle_hitl_warning(
        "timeout",
        context,
        f"Operation '{operation}' timed out after {timeout_seconds}s (attempt {retry_count}/{max_retries})"
    )
    
    return {
        "timeout": True,
        "retry_count": retry_count,
        "operation": operation
    } 