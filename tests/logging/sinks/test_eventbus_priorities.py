# tests/test_eventbus_priorities.py
import asyncio
import pytest
from tests.helpers.test_utils import TraceSink, AsyncTraceSink

@pytest.mark.asyncio
async def test_sink_priorities_and_sync_policy(event_bus_factory):
    """
    event_bus_factory should return an EventBus with register_sink(sink, priority, is_sync)
    and an async emit(event) method.
    """
    bus = event_bus_factory()

    disp_sync = TraceSink("display_sync")          # should run inline, first
    json_sync = TraceSink("json_sync")             # inline, second
    diag_async = AsyncTraceSink("diag_async")      # async, last

    bus.register_sink(disp_sync, priority=10, is_sync=True)
    bus.register_sink(json_sync, priority=20, is_sync=True)
    bus.register_sink(diag_async, priority=30, is_sync=False)

    evt = {"event_type": "node_end", "thread_id": "T1"}

    await bus.custom_emit(evt)

    # Inline sinks must have been called immediately, and before async one
    assert [e["sink"] for e in disp_sync.events] == ["display_sync"]
    assert [e["sink"] for e in json_sync.events] == ["json_sync"]

    # Allow the async sink to run
    await asyncio.sleep(0.01)
    assert [e["sink"] for e in diag_async.events] == ["diag_async"]
