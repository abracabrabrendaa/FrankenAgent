#!/usr/bin/env python3
"""
Policy Compiler

Compiles existing router/HITL workflow configuration into a FlowPolicy.
This preserves backward compatibility while consolidating control decisions.
"""

from __future__ import annotations

from typing import Optional, Dict, Any, List, Callable
from core.frameworks.langgraph.core.graph.policy_spec import FlowPolicy, Rule, HumanReq
from core.workflows.main.utils.workflow_config import WorkflowConfig
from pathlib import Path
import json
import importlib
from core.tools.logging.core.manager import get_logger
from core.tools.logging.config.config import get_logger as get_log_manager


def _router_rules(config: WorkflowConfig) -> List[Rule]:
    rules: List[Rule] = []
    # Per-node postprocess to goto rules: compile 'always' and 'when'
    try:
        for node in (config.nodes or []):
            post_cfg = getattr(node, "postprocess", None)
            if not isinstance(post_cfg, dict):
                continue
            always = list(post_cfg.get("always", []))
            if always:
                # Legacy postprocess 'always' rules are deprecated
                # Use policy YAML instead for routing decisions
                pass
            # Conditional 'when' rules
            when_rules: List[Dict[str, Any]] = list(post_cfg.get("when", []))
            for wr in when_rules:
                to_target = wr.get("to")
                expr = wr.get("if")
                if not to_target or not expr:
                    continue
                node_name = node.name
                pred = _build_predicate_for_when(expr, node_name)
                rules.append(
                    Rule(
                        when=pred,
                        goto=[to_target] if isinstance(to_target, str) else list(to_target)
                    )
                )
    except Exception:
        pass
    return rules


def _hitl_rules(config: WorkflowConfig) -> List[Rule]:
    # Controller should not auto-inject HITL. Native HITL nodes raise interrupts.
    # Keep this empty; use YAML/JSON policy if you need controller-driven HITL.
    return []


def compile_workflow_policy(config: WorkflowConfig) -> Optional[FlowPolicy]:
    # 1) Try file-based policy first: config/workflows/<name>.policy.(yaml|json)
    fb = _load_file_based_policy(config.name)
    if fb and fb.rules:
        # Emit via unified logger if enabled
        if _policy_debug_enabled():
            get_logger().emit("debug", origin="policy_loader", message="file_policy_loaded", workflow=config.name, rules=len(fb.rules))
        return fb

    # 2) Fallback to compiled rules from existing configs (engine-generic only)
    rules: List[Rule] = []
    # NOTE: Do not embed workflow-specific policies here. Only generic HITL/router rules.
    rules.extend(_hitl_rules(config))
    rules.extend(_router_rules(config))
    if not rules:
        if _policy_debug_enabled():
            get_logger().emit("debug", origin="policy_loader", message="no_compiled_rules", workflow=config.name)
        return FlowPolicy(rules=[])
    if _policy_debug_enabled():
        get_logger().emit("debug", origin="policy_loader", message="compiled_rules", workflow=config.name, rules=len(rules))
    return FlowPolicy(rules=rules)


# ----------------- helpers -----------------

def _build_predicate_for_when(expr: Dict[str, Any], node_name: str) -> Callable[[Dict[str, Any]], bool]:
    """
    Build a predicate for a postprocess 'when' expression. Supports patterns like:
      {"any": {"over": "state.ideas", "where": {">=": [{"get": "i.score"}, 0.85]}}}
    
    NOTE: Legacy postprocess routing is deprecated. Use policy YAML instead.
    """
    def _get(path: str, state: Dict[str, Any], i_ctx: Optional[Dict[str, Any]] = None):
        cur: Any = state
        if path.startswith("state."):
            path = path[len("state."):]
        # support i.* reference
        if path.startswith("i.") and i_ctx is not None:
            return i_ctx.get(path[len("i."):])
        for part in path.split("."):
            if not isinstance(cur, dict):
                return None
            cur = cur.get(part)
            if cur is None:
                return None
        return cur

    def _compare(op: str, lhs_val: Any, rhs_val: Any) -> bool:
        try:
            if op == ">=":
                return lhs_val >= rhs_val
            if op == ">":
                return lhs_val > rhs_val
            if op == "<=":
                return lhs_val <= rhs_val
            if op == "<":
                return lhs_val < rhs_val
            if op == "==":
                return lhs_val == rhs_val
            if op == "!=":
                return lhs_val != rhs_val
        except Exception:
            return False
        return False

    def _eval_expr(e: Dict[str, Any], state: Dict[str, Any]) -> bool:
        if "any" in e:
            a = e["any"]
            items = _get(a.get("over", ""), state) or []
            if not isinstance(items, list):
                return False
            comp = a.get("where", {})
            # single-op comparator
            for op, pair in comp.items():
                if not isinstance(pair, list) or len(pair) != 2:
                    return False
                lhs_spec, rhs_val = pair
                for item in items:
                    i_ctx = item if isinstance(item, dict) else {"value": item}
                    lhs_val = _get(lhs_spec.get("get", ""), state, i_ctx)
                    if _compare(op, lhs_val, rhs_val):
                        return True
            return False
        # Extend with more operators as needed
        return False

    def _pred(state: Dict[str, Any]) -> bool:
        try:
            # Legacy postprocess 'when' rules are deprecated
            # Use policy YAML instead for routing decisions
            return False
        except Exception:
            return False

    return _pred


    # Removed: QA/iteration hardcoded rules. These should live in YAML policy files.


def _load_file_based_policy(workflow_name: str) -> Optional[FlowPolicy]:
    base = Path("config/workflows")
    
    # Search for policy files recursively in subdirectories
    policy_files = []
    
    # First check root directory
    for ext in [".policy.yaml", ".policy.yml", ".policy.json"]:
        policy_path = base / f"{workflow_name}{ext}"
        if policy_path.exists():
            policy_files.append(policy_path)
    
    # Then search recursively in subdirectories
    if base.exists():
        for policy_path in base.rglob(f"{workflow_name}.policy.*"):
            if policy_path not in policy_files:
                policy_files.append(policy_path)
    
    # Process found policy files in order of preference (YAML first, then JSON)
    yaml_files = [p for p in policy_files if p.suffix in ['.yaml', '.yml']]
    json_files = [p for p in policy_files if p.suffix == '.json']
    
    # Try YAML files first
    for policy_path in yaml_files:
        try:
            yaml = importlib.import_module("yaml")  # PyYAML optional
            with open(policy_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            pol = _parse_policy_dict(data)
            if pol and pol.rules:
                # Print policy manifest
                rules = pol.rules
                for i, r in enumerate(rules, 1):
                    goto = r.goto if hasattr(r, 'goto') else None
                    stop = r.stop if hasattr(r, 'stop') else None
                    when_exprs = r.when.get("expr_all", []) if isinstance(r.when, dict) else []
                
                if _policy_debug_enabled():
                    get_logger().emit("debug", origin="policy_loader", message="yaml_loaded", path=str(policy_path), rules=(len(pol.rules) if pol else 0))
                return pol
        except Exception:
            continue

    # Try JSON files if no YAML files worked
    for policy_path in json_files:
        try:
            with open(policy_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            pol = _parse_policy_dict(data)
            if pol and pol.rules:
                # Print policy manifest
                rules = pol.rules
                
                for i, r in enumerate(rules, 1):
                    goto = r.goto if hasattr(r, 'goto') else None
                    stop = r.stop if hasattr(r, 'stop') else None
                    when_exprs = r.when.get("expr_all", []) if isinstance(r.when, dict) else []
                    
                if _policy_debug_enabled():
                    get_logger().emit("debug", origin="policy_loader", message="json_loaded", path=str(policy_path), rules=(len(pol.rules) if pol else 0))
                return pol
        except Exception:
            continue

    return None


def _parse_policy_dict(data: Dict[str, Any]) -> Optional[FlowPolicy]:
    try:
        rules_data = data.get("rules", [])
        rules: List[Rule] = []
        for idx, r in enumerate(rules_data or []):
            try:
                when = r.get("when")
                goto = r.get("goto")
                request_human = r.get("request_human")
                stop = r.get("stop")
                effects = r.get("effects")
                if request_human and isinstance(request_human, dict):
                    hr = HumanReq(**request_human)
                else:
                    hr = None
                rule_obj = Rule(
                    when=when,
                    goto=list(goto) if isinstance(goto, list) else (goto if goto is None else [goto]),
                    request_human=hr,
                    stop=stop if isinstance(stop, dict) else None,
                    effects=effects if isinstance(effects, list) else None,
                )
                rules.append(rule_obj)
            except Exception as e:
                pass
        return FlowPolicy(rules=rules)
    except Exception:
        return None


def _policy_debug_enabled() -> bool:
    try:
        cfg = get_log_manager().config
        return bool(getattr(cfg, 'policy_debug', False))
    except Exception:
        return False


