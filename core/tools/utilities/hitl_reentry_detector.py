#!/usr/bin/env python3
"""
HITL Re-Entry Detector - One-line tripwires for HITL nodes

Adds one-line tripwires to HITL nodes so you can prove whether the node was
asked to block again after completion. This catches graph routing issues.

Usage:
    from core.tools.utilities.hitl_reentry_detector import detect_reentry
    
    async def qa_hitl(state, config=None, runtime=None):
        # Add this one line at the top of your HITL function
        await detect_reentry(state, "qa_hitl")
        
        # ... rest of your HITL logic ...
"""

from typing import Dict, Any
from core.observability.hitl_audit import get_hitl_audit


async def detect_reentry(state: Dict[str, Any], node_name: str) -> None:
    """
    Detect if a HITL node is being re-entered after completion.
    
    This is a one-line tripwire that records unexpected re-entry after completion.
    If you see HITL_REENTRY_AFTER_COMPLETED in real logs, the graph routing
    is re-invoking the node after APPROVE. That's your smoking gun.
    
    Args:
        state: Workflow state dictionary
        node_name: Name of the node being executed
    """
    # Get or create HITL metadata for this node
    meta = state.setdefault("_hitl_meta", {}).setdefault(node_name, {})
    
    # Check if this node has already completed HITL
    if meta.get("completed"):
        # TRIPWIRE: record unexpected re-entry after completion
        thread_id = state.get("thread_id", "unknown")
        audit = get_hitl_audit()
        
        await audit.log(thread_id, "HITL_REENTRY_AFTER_COMPLETED", {
            "node": node_name,
            "previous_completion": meta.get("completed_at"),
            "current_state_keys": list(state.keys()),
            "meta_keys": list(meta.keys())
        })
        
        # Continue execution - this is just a tripwire, not a blocker
        # The audit log will show you exactly when this happened
    
    # Mark that we've seen this node (for tracking)
    meta["seen"] = True
    # Get current timestamp for last_seen
    try:
        audit = get_hitl_audit()
        meta["last_seen"] = getattr(audit, '_now', lambda: 0)() if hasattr(audit, '_now') else 0
    except Exception:
        # Fallback if audit system not available
        import time
        meta["last_seen"] = time.time()


def mark_hitl_completed(state: Dict[str, Any], node_name: str) -> None:
    """
    Mark a HITL node as completed.
    
    Call this when your HITL node successfully completes its human interaction.
    
    Args:
        state: Workflow state dictionary
        node_name: Name of the node being completed
    """
    meta = state.setdefault("_hitl_meta", {}).setdefault(node_name, {})
    meta["completed"] = True
    meta["completed_at"] = getattr(get_hitl_audit(), '_now', lambda: 0)() if hasattr(get_hitl_audit(), '_now') else 0


def get_hitl_meta(state: Dict[str, Any], node_name: str) -> Dict[str, Any]:
    """
    Get HITL metadata for a specific node.
    
    Args:
        state: Workflow state dictionary
        node_name: Name of the node
        
    Returns:
        Dictionary containing HITL metadata for the node
    """
    return state.get("_hitl_meta", {}).get(node_name, {})


def is_hitl_completed(state: Dict[str, Any], node_name: str) -> bool:
    """
    Check if a HITL node has completed.
    
    Args:
        state: Workflow state dictionary
        node_name: Name of the node
        
    Returns:
        True if the node has completed HITL, False otherwise
    """
    return get_hitl_meta(state, node_name).get("completed", False)


def get_all_hitl_meta(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get all HITL metadata from state.
    
    Args:
        state: Workflow state dictionary
        
    Returns:
        Dictionary containing all HITL metadata
    """
    return state.get("_hitl_meta", {})


# Convenience function for common pattern
async def with_reentry_detection(state: Dict[str, Any], node_name: str, func):
    """
    Execute a function with re-entry detection.
    
    This is a convenience wrapper that automatically detects re-entry
    and marks completion when the function succeeds.
    
    Args:
        state: Workflow state dictionary
        node_name: Name of the node being executed
        func: Async function to execute
        
    Returns:
        Result of the function execution
    """
    # Detect re-entry
    await detect_reentry(state, node_name)
    
    try:
        # Execute the function
        result = await func()
        
        # Mark as completed on success
        mark_hitl_completed(state, node_name)
        
        return result
        
    except Exception as e:
        # Don't mark as completed on failure
        # This allows retry logic to work properly
        raise
