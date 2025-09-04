#!/usr/bin/env python3
"""
DesignerAgent_v2 - AI-powered design agent (corev2)

This agent implements design functionality using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent


class DesignerAgent_v2(BaseAgent):
    """
    Dual-mode designer agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """
    
    core_prompt_template = """
Produce a **concise YAML** spec based on the user request.

Respond in a minimal YAML-style format:
agent_name: ...
description: ...
inputs:
  - ...
outputs:
  - ...
capabilities:
  - ...
tools:
  - ...
Provide no additional text or explanations, just the YAML content.
Be as concise as possible while ensuring all necessary details are included.
"""

    def __init__(self, **kwargs):
        super().__init__(
            name="DesignerAgent_v2",
            role="designer", 
            goal="you are an agent architect. Design the best possible agent specification based on the user's request and the workflow context.",
            **kwargs
        )

    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning – identical for both modes.
        ---------------------------------------------------
        ctx structure (prepared by adapters in BaseAgent):
            ctx["user_text"]         – user's raw request (standardized)
            ctx["input"]             – raw inputs dict or {"content": "..."}
            ctx["meta"]["mode"]      ∈ {"workflow", "chat"}
            ctx["state"]             – agent's persistent state
        """
        # 1️⃣ CORE PROMPT - Use compose_prompt for single source of truth
        prompt = self.compose_prompt(ctx)
        
        # 2️⃣ INFERENCE - Call LLM via service
        agent_spec = str(await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        ))

        # 3️⃣ OUTPUT - Wrap in new contract
        return {
            "reply": agent_spec,
            "artifacts": {},
            "metadata": {"action": "design"}
        }