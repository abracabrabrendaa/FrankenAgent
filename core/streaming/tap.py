#!/usr/bin/env python3
"""
Agent token tap for direct streaming when LangGraph instrumentation is bypassed.
Provides a micro-forwarder for agent LLM calls that don't go through LangGraph callbacks.
"""

from typing import Dict, Any, Optional
from core.collaboration.base.streaming_manager import StreamingManager


class AgentTokenTap:
    """Micro-forwarder for agent token streaming when LangGraph can't see the model call."""
    
    def __init__(self, run_id: str, agent: str, manager: StreamingManager):
        self.run_id = run_id
        self.agent = agent
        self.m = manager
        self._closed = False

    async def on_token(self, text: str) -> None:
        """Forward a token delta to the streaming manager."""
        if not self._closed and text:
            await self.m.publish_token(self.run_id, self.agent, text)

    async def close(self, meta: Optional[Dict[str, Any]] = None) -> None:
        """Mark the stream as complete."""
        if not self._closed:
            self._closed = True
            await self.m.complete(self.run_id, self.agent, meta or {})
