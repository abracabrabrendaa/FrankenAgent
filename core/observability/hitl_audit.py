#!/usr/bin/env python3
"""
HITL Audit Middleware - Records every app call, resume token, and node transitions

This middleware provides definitive tracing of who is causing extra pauses by recording:
- Every app call (start vs resume)
- Resume tokens and their consumption
- Node transitions and execution order
- Interrupt timing and resume attempts

Persisted by thread_id to survive process restarts.
"""

import time
from typing import Any, Dict, Optional, List
from core.tools.logging.core.manager import get_logger


class HitlAudit:
    """Records HITL execution events for debugging extra pauses"""
    
    def __init__(self, store=None):
        """Initialize with optional persistent store (Redis/DB)"""
        self.store = store or _MemoryStore()
    
    def _now(self) -> float:
        """Get current timestamp"""
        return time.time()
    
    async def log(self, thread_id: str, event: str, payload: Dict[str, Any]) -> None:
        """Log an audit event for a thread"""
        rec = {
            "ts": self._now(),
            "event": event,
            **payload
        }
        await self.store.append(thread_id, rec)
        
        # Log to unified logging system
        logger = get_logger()
        logger.emit("hitl_audit", 
                   audit_event=event, 
                   thread_id=thread_id, 
                   **payload)
    
    async def mark_pending(self, thread_id: str, interrupt: Dict[str, Any], token: str) -> None:
        """Mark an interrupt as pending with a resume token"""
        await self.store.set(thread_id, {
            "pending": {
                "interrupt": interrupt,
                "token": token,
                "created_at": self._now()
            }
        })
        await self.log(thread_id, "HITL_PENDING_SET", {
            "token": token,
            "interrupt_keys": list(interrupt.keys())
        })
    
    async def consume_pending(self, thread_id: str, token: str) -> bool:
        """Consume a pending interrupt token - returns True if valid"""
        state = await self.store.get(thread_id) or {}
        pending = state.get("pending", {})
        
        expected_token = pending.get("token")
        ok = expected_token == token
        
        await self.log(thread_id, "HITL_PENDING_CONSUME", {
            "token": token,
            "expected": expected_token,
            "ok": ok,
            "pending_keys": list(pending.keys()) if pending else []
        })
        
        if ok:
            # Clear pending state
            state["pending"] = None
            await self.store.set(thread_id, state)
        
        return ok
    
    async def get_events(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all audit events for a thread (for debugging)"""
        return await self.store.all(thread_id)
    
    async def get_pending_state(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get current pending state for a thread"""
        state = await self.store.get(thread_id) or {}
        return state.get("pending")
    
    async def assert_no_pending_on_done(self, thread_id: str) -> None:
        """Assert no pending interrupt remains after completion (for staging)"""
        state = await self.store.get(thread_id)
        if state and state.get("pending"):
            raise AssertionError(
                f"Pending interrupt left behind for {thread_id}: {state['pending']}"
            )


class _MemoryStore:
    """In-memory store for development/testing - replace with Redis/DB in production"""
    
    def __init__(self):
        self._data = {}
    
    async def append(self, thread_id: str, record: Dict[str, Any]) -> None:
        """Append a record to a thread's event list"""
        if thread_id not in self._data:
            self._data[thread_id] = {"events": [], "pending": None}
        self._data[thread_id]["events"].append(record)
    
    async def set(self, thread_id: str, data: Dict[str, Any]) -> None:
        """Set thread data (overwrites existing)"""
        if thread_id not in self._data:
            self._data[thread_id] = {"events": [], "pending": None}
        
        # Merge with existing events
        existing_events = self._data[thread_id].get("events", [])
        self._data[thread_id] = {
            "events": existing_events,
            **data
        }
    
    async def get(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get thread data"""
        return self._data.get(thread_id)
    
    async def all(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all events for a thread"""
        data = self._data.get(thread_id, {})
        return data.get("events", [])
    
    def dump_all(self) -> Dict[str, Any]:
        """Dump all data for debugging (synchronous)"""
        return self._data.copy()


# Global audit instance for easy access
_audit_instance: Optional[HitlAudit] = None


def get_hitl_audit() -> HitlAudit:
    """Get global HITL audit instance"""
    global _audit_instance
    if _audit_instance is None:
        _audit_instance = HitlAudit()
    return _audit_instance


def set_hitl_audit(audit: HitlAudit) -> None:
    """Set global HITL audit instance (for testing/injection)"""
    global _audit_instance
    _audit_instance = audit
