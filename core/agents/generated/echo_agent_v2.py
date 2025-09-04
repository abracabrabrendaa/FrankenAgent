#!/usr/bin/env python3
"""
EchoAgent_v2 - Simple echo agent for testing (corev2)

This agent implements a simple echo functionality using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent

class EchoAgent_v2(BaseAgent):
    """Simple echo agent for testing brain interface and ports"""
    
    def __init__(self, **kwargs):
        super().__init__(name="EchoAgent_v2", role="echo", goal="Echo back input", **kwargs)
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Core reasoning - same regardless of mode"""
        user_text = ctx["user_text"]
        
        # Simple echo logic
        if user_text.lower().startswith("hello"):
            reply = f"Hello! You said: {user_text}"
        elif user_text.lower().startswith("echo"):
            reply = f"Echo: {user_text[5:].strip()}"
        else:
            reply = f"You said: {user_text}"
        
        return {
            "reply": reply,
            "metadata": {
                "confidence": 1.0,
                "mode": ctx["meta"]["mode"],
                "session_id": ctx["meta"].get("session_id", "default")
            }
        } 