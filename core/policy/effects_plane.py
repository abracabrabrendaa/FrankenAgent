#!/usr/bin/env python3
"""
Effects Plane - Evaluates policy rules to generate effects jobs.
"""

from typing import Dict, List, Any


def _safe_ctx(ctx: Dict) -> Dict:
    """Expose only simple types for safe evaluation."""
    return {k: v for k, v in ctx.items() if isinstance(v, (str, int, float, bool))}


def _eval(expr: str, ctx: Dict) -> bool:
    """Safely evaluate a predicate expression."""
    try:
        return bool(eval(expr, {"__builtins__": {}}, _safe_ctx(ctx)))
    except Exception:
        return False


def _render(template: Any, ctx: Dict) -> Any:
    """Render template with context variables."""
    if isinstance(template, str):
        out = template
        for k, v in ctx.items():
            out = out.replace("{{" + k + "}}", str(v))
        return out
    if isinstance(template, dict):
        return {k: _render(v, ctx) for k, v in template.items()}
    if isinstance(template, list):
        return [_render(v, ctx) for v in template]
    return template


def plan_effects(policy_cfg: Dict, ctx: Dict) -> List[Dict]:
    """Evaluate policy effects rules and return job list."""
    rules = (policy_cfg or {}).get("effects") or []
    jobs: List[Dict] = []
    
    for rule in rules:
        when = rule.get("when", "False")
        if _eval(when, ctx):
            to = rule.get("to")
            payload = _render(rule.get("payload") or {}, ctx)
            if isinstance(to, str) and to:
                jobs.append({"to": to, "payload": payload})
    
    return jobs
