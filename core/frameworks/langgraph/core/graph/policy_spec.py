#!/usr/bin/env python3
"""
LangGraph Flow Policy Spec (engine-local)

Defines a minimal, engine-local policy model for unifying routing and HITL
decisions behind a single evaluation surface.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any, Literal, Callable, Union
from pydantic import BaseModel, Field, model_validator


Action = Literal["goto", "request_human", "stop"]


class HumanReq(BaseModel):
    type: str
    payload_schema: Optional[Dict[str, Any]] = None


Predicate = Union[str, Callable[[Dict[str, Any]], bool], Dict[str, Any]]


class Rule(BaseModel):
    """
    A single rule evaluated against workflow state.
    Exactly one action should be populated per rule.
    """

    # Accept strings, callables, or dicts (for evaluators like jsonlogic/jmespath)
    when: Predicate = Field(..., description="Predicate: str | callable | dict (jsonlogic/jmespath)")
    goto: Optional[List[str]] = None
    request_human: Optional[HumanReq] = None
    stop: Optional[Dict[str, str]] = None
    effects: Optional[List[Dict[str, Any]]] = None

    @model_validator(mode="after")
    def _one_action_only(self) -> "Rule":
        actions = sum(1 for x in (self.goto, self.request_human, self.stop) if x is not None)
        if actions > 1:
            raise ValueError("Rule must specify exactly one action")
        return self


class FlowPolicy(BaseModel):
    """
    A list of ordered rules. Order defines precedence.
    """

    rules: List[Rule] = Field(default_factory=list)


