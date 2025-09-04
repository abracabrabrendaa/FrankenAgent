#!/usr/bin/env python3
"""
Policy Interfaces - predicate and policy compilation contracts.
"""

from __future__ import annotations

from typing import Protocol, Callable, Dict, Any


class PredicateCompiler(Protocol):
    def __call__(self, when_expr) -> Callable[[Dict[str, Any]], bool]:  # pragma: no cover - protocol only
        ...


class PolicyEvaluator(Protocol):
    def compile_predicate(self, when_expr) -> Callable[[Dict[str, Any]], bool]:  # pragma: no cover - protocol only
        ...


