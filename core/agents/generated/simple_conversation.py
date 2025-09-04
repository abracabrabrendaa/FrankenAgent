#!/usr/bin/env python3
"""
SimpleConversation_v2 - Simple conversation agent (corev2)

This agent implements simple conversation using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent

class SimpleConversation(BaseAgent):
    """
    Dual-mode conversation agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="SimpleConversation",
            role="conversationalist", 
            goal="Engage in natural, helpful conversations",
            backstory="You are a friendly and engaging conversationalist who loves to chat naturally with people. You're curious, empathetic, and always ready to help with whatever topic comes up.",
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
            ctx["meta"]["agent_spec"] – workflow spec (if any)
            ctx["state"]             – agent's persistent state
        """
        
        user_text = ctx["user_text"]
        
        # Simple prompt for the LLM
        prompt = f"""
{self.backstory}

User: {user_text}

Please respond naturally and engagingly to the user's message.
"""
        
        # Let the LLM do the talking
        response = self._call_llm(prompt)
        
        return {
            "reply": response,
            "artifacts": {},
            "metadata": {"response_type": "conversational"}
        } 