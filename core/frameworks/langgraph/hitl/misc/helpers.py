"""
HITL Helpers - Lean utility functions for HITL operations

Provides simple, focused helpers for common HITL patterns:
- Interrupt state validation
- Checkpoint existence checks
- Retry logic with backoff (sync and async)
"""

import time
import asyncio
from typing import Dict, Any, Callable
from core.tools.logging.core.manager import get_logger

logger = get_logger()


def validate_interrupt_state(state: Dict[str, Any]) -> None:
    """
    Ensure we only resume if interrupt state is consistent.
    Emits a structured 'hitl_error' event on failure, then raises.
    
    Args:
        state: Workflow state dictionary
        
    Raises:
        RuntimeError: If interrupt state is invalid
    """
    if state.get("interrupted") and not state.get("can_resume", False):
        # Emit structured event
        logger.emit(
            "hitl_error",
            error_kind="invalid_interrupt_state",
            message="Cannot resume from interrupted state",
            state=state
        )
        # Fail-fast
        raise RuntimeError("Cannot resume from interrupted state")


def ensure_checkpoint(checkpointer, checkpoint_id: str) -> bool:
    """
    Return True if checkpoint exists; else emit 'hitl_warning' and return False.
    
    Args:
        checkpointer: Checkpoint store instance
        checkpoint_id: Checkpoint identifier
        
    Returns:
        bool: True if checkpoint exists, False otherwise
    """
    try:
        exists = checkpointer.exists(checkpoint_id)
        if not exists:
            # Emit structured event
            logger.emit(
                "hitl_warning",
                warning_kind="missing_checkpoint",
                message=f"Checkpoint '{checkpoint_id}' not found",
                checkpoint_id=checkpoint_id
            )
        return exists
    except Exception as e:
        # Emit structured event
        logger.emit(
            "hitl_error",
            error_kind="checkpoint_check_failed",
            message=str(e),
            checkpoint_id=checkpoint_id
        )
        return False


def retry_hitl(
    callable_fn: Callable,
    attempts: int = 3,
    delay_seconds: int = 5,
    *args,
    **kwargs
) -> Any:
    """
    Sync retry helper: emits 'hitl_warning' on each retry, 'hitl_error' if exhausted.
    
    Args:
        callable_fn: Function to retry
        attempts: Maximum number of attempts
        delay_seconds: Delay between attempts
        *args: Positional arguments for callable_fn
        **kwargs: Keyword arguments for callable_fn
        
    Returns:
        Result of callable_fn if successful
        
    Raises:
        Exception: Last exception encountered after all attempts
    """
    last_exc = None
    
    for i in range(1, attempts + 1):
        try:
            return callable_fn(*args, **kwargs)
        except Exception as e:
            # Emit structured event
            logger.emit(
                "hitl_warning",
                warning_kind="retry",
                message=str(e),
                attempt=i,
                max_retries=attempts
            )
            last_exc = e
            
            # Don't sleep on the last attempt
            if i < attempts:
                time.sleep(delay_seconds)
    
    # Emit structured event
    logger.emit(
        "hitl_error",
        error_kind="retry_exhausted",
        message=str(last_exc) if last_exc else "Unknown error",
        total_attempts=attempts
    )
    if last_exc:
        raise last_exc
    else:
        raise RuntimeError("HITL retries exhausted with unknown error")


async def async_retry_hitl(
    fn, attempts: int = 3, delay_seconds: int = 2, *args, **kwargs
):
    """
    Async retry helper: emits same structured events as the sync version.
    
    Args:
        fn: Async function to retry
        attempts: Maximum number of attempts
        delay_seconds: Delay between attempts
        *args: Positional arguments for fn
        **kwargs: Keyword arguments for fn
        
    Returns:
        Result of fn if successful
        
    Raises:
        Exception: Last exception encountered after all attempts
    """
    last_exc = None
    for i in range(1, attempts + 1):
        try:
            return await fn(*args, **kwargs)
        except Exception as e:
            # Emit structured event
            logger.emit(
                "hitl_warning",
                warning_kind="async_retry",
                message=str(e),
                attempt=i,
                max_retries=attempts
            )
            last_exc = e
            if i < attempts:
                await asyncio.sleep(delay_seconds)
    
    # Emit structured event
    logger.emit(
        "hitl_error",
        error_kind="async_retry_exhausted",
        message=str(last_exc) if last_exc else "Unknown error",
        total_attempts=attempts
    )
    if last_exc:
        raise last_exc
    else:
        raise RuntimeError("Async HITL retries exhausted with unknown error")


def validate_hitl_request(request: Dict[str, Any]) -> bool:
    """
    Validate HITL request structure.
    
    Args:
        request: HITL request dictionary
        
    Returns:
        bool: True if request is valid
    """
    required_fields = ["agent_name", "stage", "content"]
    return all(field in request for field in required_fields)


def validate_hitl_response(response: Dict[str, Any]) -> bool:
    """
    Validate HITL response structure.
    
    Args:
        response: HITL response dictionary
        
    Returns:
        bool: True if response is valid
    """
    if not response.get("decision"):
        return False
    
    
    # Validate rewrite decision
    if response["decision"] == "rewrite":
        rewrite_text = response.get("rewrite_text", "")
        if not rewrite_text or len(rewrite_text.strip()) < 10:
            return False
    
    return True 