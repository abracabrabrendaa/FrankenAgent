#!/usr/bin/env python3
"""
HITL Compile-time Injector

Converts workflow HITL configuration into static interrupt sets.
Enforces compile-time-only interrupt policy.
"""

from typing import Dict, List, Tuple, Any

def compute_interrupt_sets(workflow_cfg: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Return (interrupt_before, interrupt_after) from workflow config.
    
    This function handles compile-time LangGraph interrupts only.
    
    Modes:
    - 'pre' → interrupt_before (LangGraph pauses before node runs)
    - 'post' → interrupt_after (LangGraph pauses after node completes)
    - 'mid' → NOT handled here (wrapper handles in-node interruption)
    """
    before, after = [], []
    
    for node in workflow_cfg.get("nodes", []):
        node_name = node.get("name")
        if not node_name:
            continue
            
        hitl = node.get("hitl") or {}
        if not hitl.get("enabled"):
            continue
            
        mode = (hitl.get("mode") or "post").lower()
        if mode == "pre":
            before.append(node_name)
        elif mode == "post":
            after.append(node_name)
        elif mode == "mid":
            # Mid mode uses in-node interruption via wrapper
            # No compile-time interrupt needed
            continue
        else:
            raise ValueError(f"Unknown HITL mode '{mode}' for node '{node_name}'. Must be 'pre', 'post', or 'mid'")
    
    return before, after
