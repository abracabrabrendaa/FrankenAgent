#!/usr/bin/env python3
"""
HITL Canary Node - Always interrupts when HITL is enabled

This node is used for testing the HITL interrupt path. It always interrupts
when _enable_hitl_cli is true, allowing us to verify that the driver can
catch interrupts and resume properly.

Uses LangGraph v0.40+ interrupt() API instead of GraphInterrupt exceptions.
"""

from typing import Dict, Any, Callable
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin


def _resolve_interrupt_callable():
    """Robust resolver for LangGraph interrupt callable across different builds"""
    try:
        # Try the correct import path first
        from langgraph.types import interrupt
        if callable(interrupt):
            return interrupt
    except Exception:
        pass
    
    try:
        # Fallback to prebuilt module
        from langgraph.prebuilt import interrupt as maybe
        if callable(maybe):
            return maybe
        fn = getattr(maybe, "interrupt", None)
        if callable(fn):
            return fn
    except Exception:
        pass
    
    try:
        # Try importing prebuilt.interrupt as module
        import langgraph.prebuilt.interrupt as mod
        fn = getattr(mod, "interrupt", None)
        if callable(fn):
            return fn
    except Exception:
        pass
    
    raise ImportError("Could not resolve LangGraph interrupt() callable.")

# Resolve interrupt callable once at module load
_interrupt: Callable = _resolve_interrupt_callable()


class HITLCanaryNodePlugin(NodeTypePlugin):
    """HITL Canary node: always interrupts when HITL CLI is enabled using LGv2 interrupt() API."""

    @property
    def name(self) -> str:
        return "hitl_canary"

    def create_node_function(self, node_config) -> Callable:
        async def node_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Check if HITL CLI is enabled
            if state.get("_enable_hitl_cli"):
                # Always interrupt with a simple payload using modern interrupt() API
                canary_payload = {
                    "type": "hitl_pause",
                    "node_name": "hitl_canary",
                    "menu_options": ["APPROVE", "EXIT"],
                    "menu_descriptions": {
                        "APPROVE": "Continue to next node",
                        "EXIT": "Stop workflow"
                    },
                    "prompt": "HITL Canary: approve to continue.",
                    "context": {
                        "workflow_name": state.get("workflow_name", "unknown"),
                        "thread_id": state.get("thread_id", "unknown"),
                        "canary_test": True
                    }
                }
                
                # Use modern interrupt() API instead of raising GraphInterrupt
                human_decision = _interrupt(canary_payload)
                
                # Return the human decision data (this is what the driver expects)
                if isinstance(human_decision, dict):
                    return {
                        'hitl_decision': human_decision,
                        'hitl_response': human_decision,
                        'user_decision': human_decision.get('user_decision') or human_decision.get('decision'),
                        'refinement_notes': human_decision.get('agent_feedback') or human_decision.get('refinement_notes'),
                        '_hitl_completed': True
                    }
                else:
                    # Fallback if human_decision is not a dict
                    return {
                        'hitl_decision': human_decision,
                        'hitl_response': human_decision,
                        'user_decision': str(human_decision),
                        'refinement_notes': None,
                        '_hitl_completed': True
                    }
            
            # If HITL not enabled, just pass through
            return {}

        return node_function
