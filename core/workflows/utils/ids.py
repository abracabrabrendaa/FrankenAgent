# core/ids.py
from __future__ import annotations
from dataclasses import dataclass, replace
import contextvars
import time
import uuid
from typing import Optional


def _new_ulid() -> str:
    """Generate a unique ID with timestamp prefix for human readability"""
    return f"{int(time.time()*1000)}-{uuid.uuid4()}"


@dataclass(frozen=True)
class ExecutionIDs:
    execution_id: str  # stable across resumes
    attempt: int       # 0,1,2,...

    def next_attempt(self) -> "ExecutionIDs":
        """Create next attempt with incremented attempt number"""
        return replace(self, attempt=self.attempt + 1)

    def stream_id(self, label: str) -> str:
        """Derive stream ID from execution context and label"""
        return f"{self.execution_id}.r{self.attempt}.{label}"


# Context variables for async workflow execution
_C_IDS: contextvars.ContextVar[Optional[ExecutionIDs]] = contextvars.ContextVar("exec_ids", default=None)
_C_STREAM: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("stream_label", default=None)


# Public API (minimal)
def new_execution() -> ExecutionIDs:
    """Create new execution context with attempt 0"""
    return ExecutionIDs(_new_ulid(), 0)


def set_execution(ids: ExecutionIDs):
    """Set execution context in current async context"""
    return _C_IDS.set(ids)


def get_execution() -> ExecutionIDs:
    """Get current execution context - fails if not set"""
    ids = _C_IDS.get()
    if ids is None:
        raise RuntimeError("ExecutionIDs not set")
    return ids


def clear_execution(token):
    """Clear execution context - only needed if manually set_execution"""
    _C_IDS.reset(token)


class exec_scope:
    """Context manager for execution scope"""
    def __init__(self, ids: ExecutionIDs):
        self.ids = ids
        self._tok: Optional[contextvars.Token[Optional[ExecutionIDs]]] = None
        
    def __enter__(self):
        self._tok = set_execution(self.ids)
        return self.ids
        
    def __exit__(self, *a):
        if self._tok is not None:
            _C_IDS.reset(self._tok)


def bump_attempt() -> ExecutionIDs:
    """Increment attempt number in current execution context"""
    ids = get_execution().next_attempt()
    set_execution(ids)
    return ids


class stream_scope:
    """Context manager for stream scope within execution"""
    def __init__(self, label: str):
        self.label = label
        self._tok: Optional[contextvars.Token[Optional[str]]] = None
        
    def __enter__(self):
        self._tok = _C_STREAM.set(self.label)
        return current_stream_id()
        
    def __exit__(self, *a):
        if self._tok is not None:
            _C_STREAM.reset(self._tok)


def current_stream_id() -> Optional[str]:
    """Get current stream ID if both execution and stream context are set"""
    ids, lbl = _C_IDS.get(), _C_STREAM.get()
    return ids.stream_id(lbl) if (ids and lbl) else None


def envelope(kind: str, payload: dict) -> dict:
    """Create event envelope with execution context
    
    Returns a flattened event structure that matches the logging system's expectations.
    The payload fields are merged with execution context fields.
    """
    ids = get_execution()
    out = {
        "kind": kind, 
        "execution_id": ids.execution_id, 
        "attempt": ids.attempt
    }
    
    # Merge payload fields (flattened)
    out.update(payload)
    
    # Add stream_id if in stream context
    sid = current_stream_id()
    if sid:
        out["stream_id"] = sid
        
    return out
