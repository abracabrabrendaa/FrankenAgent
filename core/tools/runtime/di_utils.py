#!/usr/bin/env python3
"""
Centralized DI utilities for tool resource management
Provides canonical helpers for thread-scoped resource access
"""

from typing import Callable, Awaitable, Any, Tuple
from core.tools.runtime.thread_registry import get_resources


async def tool_scoped_get(
    thread_id: str,
    kind: str,
    key_parts: Tuple[Any, ...],
    factory: Callable[[], Awaitable[Any]],
) -> Any:
    """
    Get or create a tool-scoped resource using canonical key format.
    
    Args:
        thread_id: Thread identifier for isolation
        kind: Resource type (e.g., "http_client", "db_connection")
        key_parts: Additional identifying parts (e.g., base_url, timeout)
        factory: Async factory function to create the resource
        
    Returns:
        The resource instance (cached after first creation)
        
    Example:
        client = await tool_scoped_get(
            ctx["thread_id"], "http_client", (base_url, timeout),
            lambda: httpx.AsyncClient(base_url=base_url, timeout=timeout)
        )
    """
    # Canonical DI key: ("tool", kind, *key_parts, thread_id)
    rm = get_resources(thread_id)
    key = ("tool", kind, *key_parts, thread_id)
    return await rm.get(key, factory)
