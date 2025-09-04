#!/usr/bin/env python3
"""
Streaming utilities - centralized helper for agent streaming and cancellation.

This module contains a small helper that drives an agent's streaming loop,
publishes token deltas, observes cancellation via StreamingManager, and returns
the final AgentMessage when available.
"""

from typing import Any, Optional, Iterable
from contextlib import aclosing

from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType


async def process_agent_stream(
    *,
    agent: Any,
    input_messages: Iterable[Any],
    stream_id: Optional[str],
    streaming_manager: Any,
    agent_name: str,
    session_id: str,
    turn_number: int,
) -> Optional[AgentMessage]:
    """
    Drive an agent's on_messages_stream(), publish token deltas, and return the
    final AgentMessage if produced. Respects a stream-scoped cancellation token
    attached to the StreamingManager.

    Args:
        agent: The streaming-capable agent (must implement on_messages_stream)
        input_messages: Iterable of TextMessage-like inputs for the agent
        stream_id: Optional stream correlation id
        streaming_manager: StreamingManager instance or None
        agent_name: Name of the agent (for publishing)
        session_id: Collaboration session id
        turn_number: Turn number for final message metadata
    """
    # Lazy import to avoid heavy deps on module import
    from core.frameworks.autogen.base.cancellation import CancellationToken

    # Get a per-stream cancellation token if available
    token = None
    if stream_id is not None and streaming_manager and hasattr(streaming_manager, "get_cancel_token"):
        token = streaming_manager.get_cancel_token(stream_id)
    token = token or CancellationToken()

    try:


        async with aclosing(agent.on_messages_stream(input_messages, token)) as agen:
            async for event in agen:
                # Stop immediately on cancellation
                if getattr(token, "is_cancelled", False):
                    break

                # Publish deltas if available
                if streaming_manager and hasattr(event, "content") and isinstance(event.content, str):
                    if stream_id is not None and hasattr(streaming_manager, "publish_token"):
                        await streaming_manager.publish_token(stream_id, agent_name, event.content)
                    elif hasattr(streaming_manager, "broadcast_token_delta"):
                        await streaming_manager.broadcast_token_delta(agent_name, event.content, stream_id)

                # Detect final response across common event shapes
                if hasattr(event, "chat_message") and getattr(event.chat_message, "content", None):
                    # Complete the stream and return final message
                    if stream_id is not None and streaming_manager and hasattr(streaming_manager, "complete"):
                        try:
                            await streaming_manager.complete(
                                stream_id,
                                agent_name,
                                {"session_id": session_id, "turn_number": turn_number},
                            )
                        except Exception:
                            pass
                    return AgentMessage(
                        sender=agent_name,
                        message_type=MessageType.RESPONSE,
                        content=event.chat_message.content,
                        session_id=session_id,
                        turn_number=turn_number,
                    )
        # No final message produced
        return None
    except Exception as e:
        # Convert stream failure into terminal SYSTEM message per fail-fast philosophy
        terminal = AgentMessage(
            sender=agent_name,
            message_type=MessageType.SYSTEM,
            content=f"[{agent_name}] stream failed: {e!r}",
            session_id=session_id,
            turn_number=turn_number,
        )
        # Mark stream complete with error for subscribers
        if stream_id is not None and streaming_manager and hasattr(streaming_manager, "complete"):
            try:
                await streaming_manager.complete(stream_id, agent_name, {"error": repr(e), "is_terminal": True})
            except Exception:
                pass
        return terminal


