#!/usr/bin/env python3
"""
Lightweight per-thread runtime registry for non-serializable objects.

Stores workflow agents and plugin lists keyed by a thread_id so they are
retrievable at execution time without persisting into the LangGraph state.
"""

from __future__ import annotations

from typing import Dict, Any, List, Optional, Callable
from core.tools.runtime.resource_manager import ResourceManager

_THREAD_AGENTS: Dict[str, Dict[str, Any]] = {}
_THREAD_PLUGINS: Dict[str, List[Any]] = {}
_LAST_AGENTS: Dict[str, Any] | None = None
_LAST_PLUGINS: List[Any] | None = None

# Lazy resolver pattern for HITL workflows
_THREAD_RESOLVERS: Dict[str, Dict[str, Callable]] = {}
_THREAD_CACHE: Dict[str, Dict[str, Any]] = {}

# Resource management per thread
_THREAD_RESOURCES: Dict[str, ResourceManager] = {}


def register_thread(execution_id: str, agents: Dict[str, Any], plugins: List[Any]) -> None:
    global _LAST_AGENTS, _LAST_PLUGINS
    
    _THREAD_AGENTS[execution_id] = agents or {}
    _THREAD_PLUGINS[execution_id] = plugins or []
    _LAST_AGENTS = _THREAD_AGENTS[execution_id]
    _LAST_PLUGINS = _THREAD_PLUGINS[execution_id]


def register_factories(execution_id: str, factories: Dict[str, Callable]) -> None:
    """Register lazy factories for this execution
    
    Args:
        execution_id: Unique execution identifier
        factories: Dict of key -> factory function pairs
                  e.g., {'agent.main': lambda: Agent(...), 'tool.web': lambda: WebTool(...)}
    """
    _THREAD_RESOLVERS[execution_id] = dict(factories)
    _THREAD_CACHE[execution_id] = {}


def get_resources(execution_id: str) -> ResourceManager:
    """Get or create ResourceManager for this execution"""
    rm = _THREAD_RESOURCES.get(execution_id)
    if not rm:
        rm = ResourceManager()
        _THREAD_RESOURCES[execution_id] = rm
    return rm


async def close_resources(execution_id: str):
    """Close and cleanup resources for this execution"""
    rm = _THREAD_RESOURCES.pop(execution_id, None)
    if rm:
        await rm.close_all()


def resolve(execution_id: str, key: str) -> Any:
    """Lazy load: first check cache, else build via factory and memoize
    
    Args:
        execution_id: Execution identifier
        key: Dependency key to resolve
        
    Returns:
        Resolved instance (cached after first creation)
        
    Raises:
        RuntimeError: If no resolver registered for execution
        KeyError: If unknown dependency key
    """
    cache = _THREAD_CACHE.get(execution_id)
    factories = _THREAD_RESOLVERS.get(execution_id)
    
    if cache is None or factories is None:
        raise RuntimeError(f"No resolver registered for execution_id={execution_id}")

    if key in cache:
        return cache[key]
    if key not in factories:
        raise KeyError(f"Unknown dependency '{key}' for execution_id={execution_id}")

    instance = factories[key]()  # lazy instantiate
    cache[key] = instance
    return instance


def get_agents(execution_id: Optional[str]) -> Dict[str, Any]:
    if not execution_id:
        return _LAST_AGENTS or {}
    
    result = _THREAD_AGENTS.get(execution_id, _LAST_AGENTS or {})
    return result


def get_plugins(execution_id: Optional[str]) -> List[Any]:
    if not execution_id:
        return _LAST_PLUGINS or []
    return _THREAD_PLUGINS.get(execution_id, _LAST_PLUGINS or [])


def clear_thread(execution_id: str) -> None:
    _THREAD_AGENTS.pop(execution_id, None)
    _THREAD_PLUGINS.pop(execution_id, None)
    _THREAD_RESOLVERS.pop(execution_id, None)
    _THREAD_CACHE.pop(execution_id, None)
    # Note: close_resources() should be called separately for proper cleanup


