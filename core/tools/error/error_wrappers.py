"""
Universal error-capture decorators for critical I/O and agent boundaries.

Provides fail-fast error handling with debug capture and immediate visual feedback.
"""

import functools
import asyncio
import os
from typing import Callable, Any, TypeVar, cast, Dict

from core.tools.error.debug_error_capture import debug_capture

F = TypeVar("F", bound=Callable[..., Any])

DEBUG_ENABLED = os.getenv("LOG_LEVEL", "").upper() == "DEBUG"

def extract_context(args, kwargs, kind: str) -> Dict[str, Any]:
    """Extract relevant context based on function type"""
    context = {}
    
    if kind == "agent":
        # Extract agent name from args/kwargs
        if args and hasattr(args[0], 'name'):
            context['agent_name'] = args[0].name
        context['inputs'] = kwargs.get('inputs', {})
        
    elif kind == "node":
        # Extract node info from state
        if args and isinstance(args[0], dict):
            state = args[0]
            context['node_name'] = state.get('node_name')
            context['workflow_name'] = state.get('workflow_name')
            
    elif kind == "io":
        # Extract I/O context
        context['function_name'] = kwargs.get('func_name', 'unknown')
        context['args_count'] = len(args)
        context['kwargs_keys'] = list(kwargs.keys()) if kwargs else []
        
    return context

def capture_and_raise(kind: str):
    """
    Decorator factory — kind = 'agent' | 'node' | 'io'.

    Usage:
        @capture_and_raise("agent")
        def run_agent(...):
            ...

        @capture_and_raise("node")
        async def node_function(state):
            ...

        @capture_and_raise("io")
        def call_external_api(url, payload):
            ...
    """
    def decorator(func: F) -> F:
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    # PASSTHROUGH: Allow GraphInterrupt to pass through for HITL nodes
                    try:
                        from langgraph.errors import GraphInterrupt
                        if isinstance(e, GraphInterrupt):
                            raise  # Re-raise immediately without error capture
                    except ImportError:
                        pass  # LangGraph not available, continue with normal error handling
                    if DEBUG_ENABLED:
                        # Extract context based on function type
                        context = extract_context(args, kwargs, kind)
                        
                        # Capture rich error context
                        if kind == "agent":
                            debug_capture.capture_agent_error(
                                agent_name=context.get('agent_name', func.__qualname__),
                                error=e,
                                task=kwargs.get("task"),
                                inputs=context.get('inputs'),
                            )
                        elif kind == "node":
                            debug_capture.capture_node_error(
                                node_name=context.get('node_name', func.__qualname__),
                                error=e,
                                node_config=kwargs.get("node_config"),
                                state=args[0] if args else {},
                            )
                        else:  # generic I/O
                            debug_capture.capture_error(
                                error=e,
                                operation=func.__qualname__,
                                context=context
                            )
                        
                        # Emit structured event for logging using standard logging manager
                        try:
                            from core.tools.logging.core.manager import get_logger
                            logger = get_logger()
                            payload = {
                                "error_type": type(e).__name__,
                                "error_message": str(e),
                                "function_name": func.__qualname__,
                                **context
                            }
                            logger.emit("error_captured", **payload)
                        except ImportError:
                            pass  # Graceful fallback if logging manager not available
                    
                    # FAIL FAST – re-raise so workflow aborts
                    raise
            return cast(F, async_wrapper)
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    # PASSTHROUGH: Allow GraphInterrupt to pass through for HITL nodes
                    try:
                        from langgraph.errors import GraphInterrupt
                        if isinstance(e, GraphInterrupt):
                            raise  # Re-raise immediately without error capture
                    except ImportError:
                        pass  # LangGraph not available, continue with normal error handling
                    if DEBUG_ENABLED:
                        # Extract context based on function type
                        context = extract_context(args, kwargs, kind)
                        
                        # Capture rich error context
                        if kind == "agent":
                            debug_capture.capture_agent_error(
                                agent_name=context.get('agent_name', func.__qualname__),
                                error=e,
                                task=kwargs.get("task"),
                                inputs=context.get('inputs'),
                            )
                        elif kind == "node":
                            debug_capture.capture_node_error(
                                node_name=context.get('node_name', func.__qualname__),
                                error=e,
                                node_config=kwargs.get("node_config"),
                                state=args[0] if args else {},
                            )
                        else:  # generic I/O
                            debug_capture.capture_error(
                                error=e,
                                operation=func.__qualname__,
                                context=context
                            )
                        
                        # Emit structured event for logging using standard logging manager
                        try:
                            from core.tools.logging.core.manager import get_logger
                            logger = get_logger()
                            payload = {
                                "error_type": type(e).__name__,
                                "error_message": str(e),
                                "function_name": func.__qualname__,
                                **context
                            }
                            logger.emit("error_captured", **payload)
                        except ImportError:
                            pass  # Graceful fallback if logging manager not available
                    
                    # FAIL FAST – re-raise so workflow aborts
                    raise
            return cast(F, sync_wrapper)
    return decorator 