from typing import Dict, Any, Iterable

try:
    from core.policy.registry import get_policy_engine
    # Ensure jsonlogic evaluator is imported and registered
    import core.policy.evaluators.jsonlogic
except Exception:
    get_policy_engine = None

_DEFAULTS = {"enabled": False, "mode": "post", "artifact_key": "output"}

def resolve_hitl_config_via_rules(node_name: str, state: Dict[str, Any], workflow_cfg: Dict[str, Any]) -> Dict[str, Any]:
    cfg = dict(_DEFAULTS)
    
    # First, check if this specific node has HITL configuration
    nodes = workflow_cfg.get("nodes", [])
    node_config = None
    for node in nodes:
        if isinstance(node, dict) and node.get("name") == node_name:
            node_config = node
            break
    
    # If node has HITL config, start with that
    if node_config and node_config.get("hitl"):
        node_hitl = node_config["hitl"]
        if isinstance(node_hitl, dict):
            cfg.update(node_hitl)
    
    # Then apply workflow-level HITL rules (these can override node-level config)
    hitl = (workflow_cfg or {}).get("hitl") or {}
    rules: Iterable[Dict[str, Any]] = hitl.get("rules") or []

    ctx = {
        "node_name": node_name,
        "iteration_count": state.get("iteration_count", 0),
        "goal": state.get("goal", ""),
        "workflow_name": state.get("workflow_name", ""),
        **{k: v for k, v in state.items() if not str(k).startswith("__")},
    }

    engine = get_policy_engine() if get_policy_engine else None
    for rule in rules:
        cond = (rule.get("when") or {}).get("jsonlogic")
        ok = True if cond is None else bool(engine.evaluate("jsonlogic", cond, ctx)) if engine else _fallback(cond, ctx)
        if ok:
            cfg.update(rule.get("set") or {})

    # Finally apply workflow-level defaults (these fill in missing values)
    default_overlay = hitl.get("default") or {}
    for k, v in default_overlay.items():
        cfg.setdefault(k, v)

    # Ensure required fields have sensible defaults
    cfg.setdefault("enabled", False)
    cfg.setdefault("mode", "post")
    cfg.setdefault("artifact_key", "output")
    return cfg

def _fallback(expr: Dict[str, Any], ctx: Dict[str, Any]) -> bool:
    if not isinstance(expr, dict) or not expr: return False
    op, val = next(iter(expr.items()))
    if op in ("and","or"):
        items = [ _fallback(x, ctx) for x in val ]
        return all(items) if op=="and" else any(items)
    if op in ("==","!=","<"):
        a, b = val
        if isinstance(a, dict) and "var" in a: a = ctx.get(a["var"])
        if isinstance(b, dict) and "var" in b: b = ctx.get(b["var"])
        try:
            if op == "==":
                return a == b
            elif op == "!=":
                return a != b
            elif op == "<":
                # Only compare if both values are comparable numeric types
                if (a is not None and b is not None and 
                    not isinstance(a, dict) and not isinstance(b, dict) and
                    isinstance(a, (int, float)) and isinstance(b, (int, float))):
                    return a < b
                return False
        except (TypeError, ValueError):
            return False
    return False
