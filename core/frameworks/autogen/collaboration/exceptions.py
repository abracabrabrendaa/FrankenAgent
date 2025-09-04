"""
Collaboration Exceptions - Centralized exception definitions

This module consolidates all collaboration-related exception classes
to eliminate duplication across the collaboration system.
"""


class CollaborationError(Exception):
    """Base exception for collaboration errors"""
    pass


class AgentError(CollaborationError):
    """Agent-specific errors (creation, execution, communication)"""
    pass


class StateError(CollaborationError):
    """State management errors (session, validation)"""
    pass


class PatternError(CollaborationError):
    """Pattern-specific errors (speaker selection, termination)"""
    pass
