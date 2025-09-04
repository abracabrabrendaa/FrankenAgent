#!/usr/bin/env python3

from __future__ import annotations

from typing import Callable, Dict, Any, Tuple
from functools import lru_cache

Compiler = Callable[[Dict[str, Any]], Callable[[Dict[str, Any]], bool]]

class _PolicyEngine:
    def __init__(self):
        self._compilers: Dict[str, Compiler] = {}

    def register(self, name: str, compiler: Compiler) -> None:
        self._compilers[name] = compiler

    @lru_cache(maxsize=256)
    def _compiled(self, name: str, expr_key: Tuple[str, str]) -> Callable[[Dict[str, Any]], bool]:
        name_key, expr_json = expr_key
        if name_key not in self._compilers:
            raise KeyError(f"No compiler registered for policy '{name_key}'")
        import json
        expr = json.loads(expr_json)
        return self._compilers[name_key](expr)

    def evaluate(self, name: str, expr: Dict[str, Any], ctx: Dict[str, Any]) -> bool:
        # Cache key: (name, expr as stable JSON string)
        import json
        expr_json = json.dumps(expr, sort_keys=True, separators=(",", ":"))
        pred = self._compiled(name, (name, expr_json))
        return bool(pred(ctx))

_engine_singleton: _PolicyEngine = _PolicyEngine()

def get_policy_engine() -> _PolicyEngine:
    return _engine_singleton


