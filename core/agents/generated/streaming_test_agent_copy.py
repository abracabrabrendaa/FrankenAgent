#!/usr/bin/env python3
"""
StreamingTestAgentCopy_v2 - Copy of test agent for streaming functionality (corev2)

This agent implements streaming test functionality using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import AsyncGenerator, Dict, Any, Sequence, Union, Protocol, AsyncIterator, Optional
import asyncio
import uuid

from core.agents.core.infra.agno_base import BaseAgent
from core.autogen.messages import TextMessage
from core.autogen_adopt._group_chat.messages import ModelClientStreamingChunkEvent
from core.autogen.response import Response
from core.agents.generatedv2.openai_stream_llm import MockLLM


# MockLLM moved to openai_stream_llm.py for consistency


class StreamingTestAgent(BaseAgent):
    """Enhanced agent that supports role-based LLM streaming for multi-agent tests."""

    def __init__(self, name: str = "StreamingTestAgent", role: str = "test_streaming", 
                 token_set: str = "HELLO", delay: float = 0.01, llm: Optional[MockLLM] = None):
        super().__init__(
            name=name,
            role=role,
            goal=f"Test streaming functionality as {role} by producing tokens"
        )
        self.token_set = token_set
        self.delay = delay
        self.streaming_called = False
        self.chunks_yielded = 0
        
        # Use provided LLM or create default mock
        if llm is None:
            self._mock_llm = MockLLM(token_set, count=5, delay=delay)
        else:
            self._mock_llm = llm

    # ---------- batch path (needed by other tests) ----------
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "reply": f"{self.token_set} response",
            "artifacts": {},
            "metadata": {}
        }

    # ---------- streaming path used by SimpleAgentContainer ----------
    async def on_messages_stream(  # type: ignore
        self,
        messages: Sequence[TextMessage],
        cancellation_token=None
    ) -> AsyncGenerator[Union[ModelClientStreamingChunkEvent, Response], None]:
        """Yield tokens from LLM stream, then a final Response."""
        self.streaming_called = True

        # Build context-aware prompt
        context = self._build_context_prompt(messages)
        
        # Stream tokens from LLM
        full_response = ""
        async for token in self._mock_llm.stream(context):
            if cancellation_token and cancellation_token.is_cancelled:
                break

            self.chunks_yielded += 1
            full_response += token
            
            yield ModelClientStreamingChunkEvent(
                content=token,
                source=self.name,
                full_message_id=str(uuid.uuid4())
            )

        # emit the full response as a final Response
        yield Response(
            chat_message=TextMessage(content=full_response, source=self.name)
        )
    
    def _build_context_prompt(self, messages: Sequence[TextMessage]) -> str:
        """Build context-aware prompt from message history."""
        if not messages:
            return f"You are a {self.role}. Respond as {self.name}."
        
        # Include recent message context
        recent_messages = messages[-3:]  # Last 3 messages for context
        context_parts = [f"You are a {self.role} ({self.name})."]
        
        for msg in recent_messages:
            context_parts.append(f"Previous: {msg.content}")
        
        context_parts.append(f"Now respond as {self.name}:")
        return " ".join(context_parts) 