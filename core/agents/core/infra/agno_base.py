#!/usr/bin/env python3
"""
BaseAgent v2: Minimal agent - just identity + contract

This implementation provides:
- Identity + contract only (no runtime concerns)
- Clean _brain() interface for business logic
- Optional streaming support via stream() method
- Services injected via ctx["svc"] from executor
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


# ─────────────────── BaseAgent ─────────────────────
class BaseAgent(ABC):
    """Minimal agent - just identity + contract"""
    
    def __init__(self, name: str, role: str, goal: str, backstory: Optional[str] = None):
        # ONLY: Identity + contract - no **kwargs to catch future leaks
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory or f"You are a {role} with expertise in achieving: {goal}."
    
    @abstractmethod
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Return {'reply': str, 'metadata'?: dict, 'artifacts'?: dict}."""
        pass
    
    def get_metadata(self) -> Dict[str, Any]:
        return {"name": self.name, "role": self.role, "goal": self.goal, "backstory": self.backstory}
    
    def compose_prompt(self, ctx: Dict[str, Any]) -> str:
        """
        Single source of truth for final prompts.
        Default: delegate to PromptService with agent-provided template if any.
        Agents may override for custom prompt logic.
        """
        tmpl = getattr(self, "core_prompt_template", ctx["user_text"])
        return ctx["svc"]["prompt"].build(core_prompt=tmpl, ctx=ctx)
    
    