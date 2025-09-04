# tests/_test_utils.py
import asyncio, time
from typing import List, Dict, Any
from core.tools.logging.core.base import BaseSink

class TraceSink(BaseSink):
    """Records (ts, name, event_type, thread_id/run_id, ordered_flag) in call order."""
    def __init__(self, name: str, is_sync: bool = True):
        super().__init__()
        self.name = name
        self.is_sync = is_sync
        self.events: List[Dict[str, Any]] = []

    def handle(self, event: dict):
        self.events.append({
            "t": time.time(),
            "sink": self.name,
            "etype": event.get("event_type") or event.get("type"),
            "rid": event.get("thread_id") or event.get("run_id"),
        })

class AsyncTraceSink(TraceSink):
    def __init__(self, name: str):
        super().__init__(name, is_sync=False)

    async def handle(self, event: dict):
        # For async sinks, we need to handle the coroutine properly
        # simulate small scheduler delay
        await asyncio.sleep(0.001)
        super().handle(event)
