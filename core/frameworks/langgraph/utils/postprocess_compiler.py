#!/usr/bin/env python3
"""
Postprocess Compiler - Compiles JSON postprocess configs into state annotators

This utility converts declarative postprocess configurations into callables that
annotate workflow state but do NOT route. Routing is handled exclusively by FlowController.
"""

from __future__ import annotations
from typing import Any, Dict, List
from core.tools.logging.core.manager import get_logger

# Very liberal type that accepts any callable - LangGraph will handle the rest
PostprocessFn = Any

def compile_postprocess_to_annotator(node_name: str,
                                  post_cfg: Dict[str, Any],
                                  *,
                                  max_fanout: int = 8) -> PostprocessFn:
    """
    post_cfg schema (lite):
      {
        "always": ["notify_slack", "audit_node"],
        "when": [
          {"to": "draft_from_top_ideas",
           "if": {"any": {"over": "state.ideas",
                          "where": {">=": [{"get": "i.score"}, 0.85]}}}}
        ]
      }
    
    Returns a callable that annotates state but does NOT route.
    Routing decisions are made exclusively by FlowController.
    """
    if not isinstance(post_cfg, dict):
        async def noop(state: Any) -> Dict[str, Any]:
            return {}
        noop.__name__ = f"annotate_after_{node_name}"
        return noop

    always: List[str] = list(post_cfg.get("always", []))
    when: List[Dict[str, Any]] = list(post_cfg.get("when", []))

    # basic validation
    errors: List[str] = []
    if len(always) > max_fanout:
        errors.append(f"too many static targets: {len(always)} > {max_fanout}")
    for i, r in enumerate(when):
        if not isinstance(r, dict) or "to" not in r or "if" not in r:
            errors.append(f"rule {i} must have 'to' and 'if'")
    if errors:
        get_logger().emit("debug", message="postprocess_config_invalid",
                  category="postprocess_compiler",
                  node_name=node_name,
                  errors=errors)
        async def noop(state: Any) -> Dict[str, Any]:
            return {}
        noop.__name__ = f"annotate_after_{node_name}"
        return noop

    # very small evaluator for the common 'any over list with >= threshold' case
    def _get(path: str, state: Any):
        cur: Any = state
        if path.startswith("state."):
            path = path[len("state."):]
        for part in path.split("."):
            if not isinstance(cur, dict):
                return None
            cur = cur.get(part)
            if cur is None:
                return None
        return cur

    def _rule_ok(rule: Dict[str, Any], state: Any) -> bool:
        expr = rule["if"]
        if "any" in expr:
            a = expr["any"]
            items = _get(a["over"], state) or []
            if not isinstance(items, list):
                return False
            comp = a["where"]  # expecting {">=": [ {"get":"i.score"}, 0.85 ] }
            if ">=" in comp:
                lhs, thr = comp[">="]
                # lhs like {"get":"i.score"} -> "score"
                key = lhs.get("get", "").replace("i.", "")
                return any(isinstance(it, dict) and (it.get(key, 0) >= thr) for it in items)
        # extend here if you need more ops
        return False

    async def postprocess_annotator(state: Any) -> Dict[str, Any]:
        """
        Annotate state with postprocess metadata but do NOT route.
        Routing decisions are made exclusively by FlowController.
        """
        # Initialize postprocess metadata if not present
        if "__postprocess__" not in state:
            state["__postprocess__"] = {}
        
        # Record postprocess configuration and evaluation results
        postprocess_meta = {
            "applied": True,
            "config": post_cfg,
            "always_targets": always,
            "when_rules": [],
            "evaluated_at": "post_node_completion"
        }
        
        # Evaluate 'when' rules and record results (but don't route)
        for r in when:
            rule_result = {
                "rule": r,
                "matched": _rule_ok(r, state),
                "target": r.get("to")
            }
            postprocess_meta["when_rules"].append(rule_result)
        
        # Annotate state with postprocess metadata
        state["__postprocess__"][node_name] = postprocess_meta
        
        # Return empty dict - no routing, just state annotation
        return {}

    postprocess_annotator.__name__ = f"annotate_after_{node_name}"
    return postprocess_annotator


def validate_postprocess_config(node_name: str, postprocess_config: Dict[str, Any]) -> List[str]:
    """
    Validate postprocess configuration and return any errors.
    
    Args:
        node_name: Name of the node being validated
        postprocess_config: Postprocess configuration to validate
        
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    
    if not isinstance(postprocess_config, dict):
        errors.append(f"Postprocess config for {node_name} must be a dict")
        return errors
    
    # Check new schema
    always = postprocess_config.get("always", [])
    when = postprocess_config.get("when", [])
    
    if not isinstance(always, list):
        errors.append(f"always for {node_name} must be a list")
    if not isinstance(when, list):
        errors.append(f"when for {node_name} must be a list")
    
    # Cap fan-out to prevent runaway edges
    total_targets = len(always)
    if total_targets > 8:
        errors.append(f"Postprocess for {node_name} has too many targets ({total_targets} > 8)")
    
    return errors
