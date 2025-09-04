"""
Context management utilities for the unified logging system.

This module provides context variables and utilities for managing workflow,
agent, and session context that can be automatically injected into log events.
"""

import contextvars
from typing import Dict, Any
from contextlib import contextmanager

# Context variables for different types of context
workflow_context = contextvars.ContextVar('workflow_context', default={})
agent_context = contextvars.ContextVar('agent_context', default={})
session_context = contextvars.ContextVar('session_context', default={})

def get_current_context() -> Dict[str, Any]:
    """
    Get all current context for automatic injection into log events.
    
    Returns:
        Dict containing merged workflow, agent, and session context
    """
    context = {}
    context.update(workflow_context.get())
    context.update(agent_context.get())
    context.update(session_context.get())
    return context

def set_workflow_context(context: Dict[str, Any]) -> None:
    """Set the current workflow context."""
    workflow_context.set(context)

def set_agent_context(context: Dict[str, Any]) -> None:
    """Set the current agent context."""
    agent_context.set(context)

def set_session_context(context: Dict[str, Any]) -> None:
    """Set the current session context."""
    session_context.set(context)

def clear_workflow_context() -> None:
    """Clear the current workflow context."""
    workflow_context.set({})

def clear_agent_context() -> None:
    """Clear the current agent context."""
    agent_context.set({})

def clear_session_context() -> None:
    """Clear the current session context."""
    session_context.set({})

@contextmanager
def workflow_context_scope(context: Dict[str, Any]):
    """
    Context manager for setting workflow context within a scope.
    
    Args:
        context: The workflow context to set
        
    Example:
        with workflow_context_scope({"workflow_id": "123", "step": "start"}):
            # Workflow context is available here
            logger.info("Workflow started")
    """
    token = workflow_context.set(context)
    try:
        yield
    finally:
        workflow_context.reset(token)

@contextmanager
def agent_context_scope(context: Dict[str, Any]):
    """
    Context manager for setting agent context within a scope.
    
    Args:
        context: The agent context to set
        
    Example:
        with agent_context_scope({"agent_id": "456", "role": "assistant"}):
            # Agent context is available here
            logger.info("Agent action executed")
    """
    token = agent_context.set(context)
    try:
        yield
    finally:
        agent_context.reset(token)

@contextmanager
def session_context_scope(context: Dict[str, Any]):
    """
    Context manager for setting session context within a scope.
    
    Args:
        context: The session context to set
        
    Example:
        with session_context_scope({"session_id": "789", "user_id": "user123"}):
            # Session context is available here
            logger.info("Session started")
    """
    token = session_context.set(context)
    try:
        yield
    finally:
        session_context.reset(token)
