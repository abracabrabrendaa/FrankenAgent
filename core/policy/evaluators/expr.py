#!/usr/bin/env python3

from __future__ import annotations

from typing import Dict, Any, Callable, cast


def compile_expr_predicate(when_expr) -> Callable[[Dict[str, Any]], bool]:
    if callable(when_expr):
        return cast(Callable[[Dict[str, Any]], bool], when_expr)

    # Handle expr_all (AND logic for multiple conditions)
    if isinstance(when_expr, dict) and "expr_all" in when_expr:
        conditions = when_expr["expr_all"]
        if not isinstance(conditions, list):
            return lambda s: False
        
        # Compile each individual condition
        compiled_conditions = []
        for i, cond in enumerate(conditions):
            if isinstance(cond, str):
                compiled_conditions.append(_compile_string_condition(cond))
            else:
                # For non-string conditions, create a predicate that always returns False
                compiled_conditions.append(lambda s: False)
        
        # Return predicate that requires ALL conditions to be true
        def _expr_all_pred(state: Dict[str, Any]) -> bool:
            results = [cond(state) for cond in compiled_conditions]
            return all(results)
        
        return _expr_all_pred

    if isinstance(when_expr, str):
        return _compile_string_condition(when_expr)

    return lambda s: False


def _compile_string_condition(text: str) -> Callable[[Dict[str, Any]], bool]:
    """Compile a single string condition into a predicate"""
    text = text.strip()

    def _get(path: str, s: Dict[str, Any]):
        cur: Any = s
        if path.startswith("state."):
            path = path[len("state."):]
        for part in path.split('.'):
            if not isinstance(cur, dict):
                return None
            cur = cur.get(part)
            if cur is None:
                return None
        return cur

    if "==" in text:
        left, right = [p.strip() for p in text.split("==", 1)]
        right = right.strip('"\'')
        return lambda s: _get(left, s) == right
    
    if "!=" in text:
        left, right = [p.strip() for p in text.split("!=", 1)]
        right = right.strip('"\'')
        return lambda s: _get(left, s) != right
    
    if " in " in text:
        # Handle "in" conditions like "state.user_decision in ['APPROVE','PROCEED']"
        left, right = [p.strip() for p in text.split(" in ", 1)]
        # Parse the right side as a list
        try:
            # Remove brackets and split by comma, strip quotes
            right = right.strip('[]')
            if right:
                values = [v.strip().strip('"\'') for v in right.split(',')]
            else:
                values = []
        except Exception:
            values = []
        return lambda s: _get(left, s) in values

    return lambda s: False


# register with engine
try:
    from core.policy.registry import get_policy_engine
    engine = get_policy_engine()
    engine.register("expr", compile_expr_predicate)
except Exception as e:
    pass


