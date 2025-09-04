#!/usr/bin/env python3
"""
Streaming adapter for LangGraph events.
Maps LangGraph astream_events to StreamingManager calls.
"""

from __future__ import annotations
from typing import Any, Mapping, TypedDict, NotRequired, Literal, TypeGuard

from core.frameworks.autogen.collaboration.base.streaming.streaming_manager import StreamingManager


# Minimal types (loose where unknown, strict where needed)
class LGEventBase(TypedDict, total=False):
    event: str
    name: NotRequired[str]
    data: NotRequired[Mapping[str, Any]]


class LGChatStreamData(TypedDict, total=False):
    # LangGraph adapters differ; accept common fields and normalize
    chunk: NotRequired[Any]       # token-ish payload
    output: NotRequired[Any]      # sometimes used instead of chunk
    name: NotRequired[str]        # node name may be placed here


# Use composition instead of inheritance to avoid type override issues
class LGChatStreamEvent(TypedDict, total=False):
    event: Literal["on_chat_model_stream", "on_llm_stream"]
    name: NotRequired[str]
    data: NotRequired[LGChatStreamData]


class LGChatEndEvent(TypedDict, total=False):
    event: Literal["on_chat_model_end", "on_llm_end"]
    name: NotRequired[str]
    data: NotRequired[Mapping[str, Any]]


def is_chat_stream(evt: Mapping[str, Any]) -> TypeGuard[LGChatStreamEvent]:
    """Type guard for chat model streaming events."""
    return evt.get("event") in ("on_chat_model_stream", "on_llm_stream")


def is_chat_end(evt: Mapping[str, Any]) -> TypeGuard[LGChatEndEvent]:
    """Type guard for chat model completion events."""
    return evt.get("event") in ("on_chat_model_end", "on_llm_end")


def _node_name(evt: Mapping[str, Any]) -> str:
    """Extract node name from event, preferring inner data.name."""
    data = evt.get("data") or {}
    # prefer inner data.name, then top-level name
    return str(data.get("name") or evt.get("name") or "")


def _normalize_token(data: Mapping[str, Any]) -> str:
    """Accept multiple shapes for token-ish content."""
    # Accept multiple shapes for token-ish content
    raw = data.get("chunk", None)
    if raw is None:
        raw = data.get("output", None)

    if isinstance(raw, str):
        return raw
    if isinstance(raw, bytes):
        try:
            return raw.decode("utf-8", "ignore")
        except Exception:
            return ""
    if isinstance(raw, Mapping):
        # Common fields across providers
        return str(
            raw.get("content")
            or raw.get("text")
            or raw.get("delta")
            or raw.get("token")
            or ""
        )
    if isinstance(raw, list):
        # Flatten list-ish chunks
        parts: list[str] = []
        for item in raw:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, Mapping):
                parts.append(str(item.get("content") or item.get("text") or ""))
        return "".join(parts)
    return ""


class StreamingAdapter:
    """Adapter that maps LangGraph events to StreamingManager calls."""
    
    def __init__(self, manager: StreamingManager):
        self.m = manager

    async def on_lg_event(
        self,
        run_id: str,
        evt: Mapping[str, Any],
        *,
        agent_map: Mapping[str, str] | None = None,
        default_agent: str = "langgraph_node",
    ) -> None:
        """
        Process a LangGraph event and route it to StreamingManager.
        
        Args:
            run_id: Canonical run identifier
            evt: LangGraph event from astream_events
            agent_map: Optional mapping from node names to agent names
            default_agent: Default agent name if none can be determined
        """
        agent_map = agent_map or {}

        if is_chat_stream(evt):
            node = _node_name(evt)
            agent = agent_map.get(node, node or default_agent)
            data = evt.get("data") or {}
            token = _normalize_token(data)
            if token:
                await self.m.publish_token(run_id, agent, token)
            return

        if is_chat_end(evt):
            node = _node_name(evt)
            agent = agent_map.get(node, node or default_agent)
            await self.m.complete(run_id, agent, {"node": node})
            return

        # Optional: handle chain start/end here if you care
        # else ignore unhandled events (or debug-log)
