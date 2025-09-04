#!/usr/bin/env python3

from __future__ import annotations

from typing import Dict, Any, Callable

def _eval_jsonlogic(rule: Dict[str, Any], data: Dict[str, Any]) -> bool:
    # Use builtin fallback evaluator for reliability
    return _fallback_eval(rule, data)

def _fallback_eval(expr: Dict[str, Any], ctx: Dict[str, Any]) -> bool:
    if not isinstance(expr, dict) or not expr: return False
    op, val = next(iter(expr.items()))
    def _v(x: Any) -> Any:
        return ctx.get(x["var"]) if isinstance(x, dict) and "var" in x else x
    if op in ("and","or"):
        r = [_fallback_eval(x, ctx) for x in val]
        return all(r) if op=="and" else any(r)
    if op in ("==","!=","<","<=" ,">",">="):
        a, b = _v(val[0]), _v(val[1])
        try: 
            if op == "==": return a == b
            elif op == "!=": return a != b
            elif op == "<": return a < b if a is not None and b is not None else False
            elif op == "<=": return a <= b if a is not None and b is not None else False
            elif op == ">": return a > b if a is not None and b is not None else False
            elif op == ">=": return a >= b if a is not None and b is not None else False
            return False
        except Exception: return False
    if op in ("!","not"):
        inner = val if isinstance(val, dict) else {"var": val}
        return not bool(_fallback_eval(inner, ctx))
    return False

def compile_jsonlogic_predicate(spec: Dict[str, Any]) -> Callable[[Dict[str, Any]], bool]:
    expr = spec.get("jsonlogic", spec) if isinstance(spec, dict) else spec
    if not isinstance(expr, dict): raise ValueError("JSONLogic spec must be a dict")
    def predicate(ctx: Dict[str, Any]) -> bool:
        return _eval_jsonlogic(expr, ctx or {})
    return predicate

# register with engine
try:
    from core.policy.registry import get_policy_engine
    get_policy_engine().register("jsonlogic", compile_jsonlogic_predicate)
except Exception:
    pass


