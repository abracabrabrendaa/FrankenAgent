#!/usr/bin/env python3
"""
AutoGen Port - Adapter for AutoGen chat integration
"""


from typing import Optional
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
from core.frameworks.autogen.comms.messages import TextMessage
from core.agents.core.streaming.dedupe_proxy import dedupe_stream_to_cm
class AutoGenPort:
    def __init__(self, executor, mode: str = "chat", default_session_id: Optional[str] = None):
        self.exec = executor
        self.mode = mode
        self.agent = executor.agent
        self.default_session_id = default_session_id or "autogen"

    def _to_agent_message(self, tm: TextMessage, *, session_id: Optional[str], turn_number: int) -> AgentMessage:
        sid = session_id or self.default_session_id
        sender = getattr(tm, "source", None) or "user"
        content = getattr(tm, "content", "")
        return AgentMessage(
            sender=sender,
            message_type=MessageType.QUERY,
            content=content,
            session_id=sid,
            turn_number=turn_number,
            context={"autogen_meta": {"source": sender}}
        )

    def on_messages_stream(self, messages, cancellation_token=None):
        """Single line for streaming - just calls dedupe_stream_to_cm"""
        tm = messages[-1]
        msg = self._to_agent_message(tm, session_id=getattr(tm, "session_id", None) or self.default_session_id, turn_number=0)
        
        async def _proxy():
            upstream = await self.exec.execute(engine="autogen", mode="stream", inputs=[msg])
            async for ev in dedupe_stream_to_cm(self.agent.name, upstream):
                yield ev
        return _proxy()

 