import asyncio
from typing import Any, AsyncGenerator, List, Dict, Optional
from dataclasses import dataclass

@dataclass
class FakeProviderEvent:
    content: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None
    delta: Optional[object] = None

class RecordingEmitter:
    def __init__(self):
        self.events = []
    
    def emit(self, evt, **kw):
        self.events.append((evt, kw))

async def fake_provider_stream_with_usage() -> AsyncGenerator[FakeProviderEvent, None]:
    # two text deltas
    yield FakeProviderEvent(content="Hello ")
    await asyncio.sleep(0)
    yield FakeProviderEvent(content="world!")
    await asyncio.sleep(0)
    # final usage-only event (no content)
    yield FakeProviderEvent(usage={
        "prompt_tokens": 12,
        "completion_tokens": 34,
        "cost_estimate": 0.001,
        "model": "deepseek-chat",
        "provider": "deepseek",
    })
