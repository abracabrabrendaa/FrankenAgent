#!/usr/bin/env python3
"""
StreamingTestAgent_v2 - Test agent for streaming functionality (corev2)

This agent implements streaming test functionality using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import AsyncGenerator, Dict, Any, Sequence, Union
import asyncio
import uuid

from core.agents.core.infra.agno_base import BaseAgent
from core.autogen.messages import TextMessage
from core.autogen_adopt._group_chat.messages import ModelClientStreamingChunkEvent
from core.autogen.response import Response

class StreamingTestAgent(BaseAgent):
    """Tiny agent that emits "Hello" token-by-token for streaming tests."""

    def __init__(self, name: str = "StreamingTestAgent", delay: float = 0.01):
        super().__init__(
            name=name,
            role="test_streaming",
            goal="Test streaming functionality by producing tokens"
        )
        self.tokens = list("Hello")          #  H e l l o
        self.delay = delay                   # Configurable delay between tokens
        self.streaming_called = False
        self.chunks_yielded = 0

    # ---------- batch path (needed by other tests) ----------
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "reply": "".join(self.tokens),
            "artifacts": {},
            "metadata": {}
        }

    # ---------- streaming path used by SimpleAgentContainer ----------
    async def on_messages_stream(  # type: ignore
        self,
        messages: Sequence[TextMessage],
        cancellation_token=None
    ) -> AsyncGenerator[Union[ModelClientStreamingChunkEvent, Response], None]:
        """Yield one chunk per token, then a final Response."""
        self.streaming_called = True

        for i, t in enumerate(self.tokens, start=1):
            if cancellation_token and cancellation_token.is_cancelled:
                break

            # configurable delay to mimic real generation
            await asyncio.sleep(self.delay)

            self.chunks_yielded += 1
            yield ModelClientStreamingChunkEvent(
                content=t,
                source=self.name,
                full_message_id=str(uuid.uuid4())
            )

        # emit the same text as a final Response
        yield Response(
            chat_message=TextMessage(content="".join(self.tokens), source=self.name)
        ) 