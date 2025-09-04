#!/usr/bin/env python3

from __future__ import annotations

from typing import Dict, Any, Callable
import importlib


def compile_jmespath_predicate(spec: Dict[str, Any]) -> Callable[[Dict[str, Any]], bool]:
    expr_text = spec.get("jmespath") if isinstance(spec, dict) else None
    if not isinstance(expr_text, str):
        return lambda s: False

    try:
        jp = importlib.import_module("jmespath")
    except Exception:
        jp = None
    if jp is None:
        return lambda s: False

    try:
        compiled = jp.compile(expr_text)
    except Exception:
        return lambda s: False

    def _pred(state: Dict[str, Any]) -> bool:
        try:
            val = compiled.search({"state": state})
            return bool(val)
        except Exception:
            return False

    return _pred


