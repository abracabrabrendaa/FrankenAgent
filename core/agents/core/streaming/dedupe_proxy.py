"""
Dedupe Proxy - Streaming deduplication proxy

This module provides streaming deduplication functionality.
"""

from contextlib import aclosing
from typing import AsyncGenerator, Any
from core.agents.core.streaming.token_mapper import extract_token
from core.frameworks.autogen.core.response import Response
from core.frameworks.autogen.comms.messages import TextMessage
from core.autogen_adopt._group_chat.messages import ModelClientStreamingChunkEvent

async def dedupe_stream_to_cm(agent_name: str, upstream: AsyncGenerator[Any, None]):
    """
    Consume raw upstream events, emit CM chunk events with de-dup,
    then emit one final Response(chat_message=...).
    """
    acc = ""  # single growing string

    def append_incremental(tok: str) -> str | None:
        nonlocal acc
        if acc and tok.startswith(acc):  # guard against accidental cumulative delta
            tok = tok[len(acc):]
        if tok:
            acc += tok
            return tok
        return None

    def append_cumulative(whole: str) -> str | None:
        nonlocal acc
        if whole.startswith(acc):          # only new suffix
            suf = whole[len(acc):]
            if suf:
                acc = whole
                return suf
            return None
        if whole != acc:                   # replacement (rare)
            acc = whole
            return whole
        return None

    async with aclosing(upstream):
        async for ev in upstream:
            inc, cum = extract_token(ev)
            if inc is not None:
                out = append_incremental(inc)
                if out:
                    yield ModelClientStreamingChunkEvent(content=out, source=agent_name)
                continue
            if cum is not None:
                out = append_cumulative(cum)
                if out:
                    yield ModelClientStreamingChunkEvent(content=out, source=agent_name)
                continue
            # unknown shape -> ignore

    # Final event to close the turn
    yield Response(chat_message=TextMessage(source=agent_name, content=acc.strip()), inner_messages=[])
