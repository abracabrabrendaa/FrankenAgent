#!/usr/bin/env python3
"""
Test LangGraph streaming integration with StreamingManager
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from core.workflows.default.event_bridge import map_langgraph_events


class MockStreamingManager:
    """Mock StreamingManager for testing"""
    
    def __init__(self):
        self.token_deltas = []
        self.completions = []
    
    async def broadcast_token_delta(self, sender, delta, msg_id):
        self.token_deltas.append({
            "sender": sender,
            "delta": delta,
            "msg_id": msg_id
        })
    
    async def complete(self, stream_id, agent_name, final_meta):
        self.completions.append({
            "stream_id": stream_id,
            "agent_name": agent_name,
            "final_meta": final_meta
        })


class MockLangGraphEvent:
    """Mock LangGraph event for testing - matches actual LangGraph structure"""
    
    def __init__(self, event_type, data=None):
        self.event = event_type
        self.data = data or {}
    
    def get(self, key, default=None):
        """Dict-like access for compatibility"""
        if key == "event":
            return self.event
        elif key == "data":
            return self.data
        return default


async def mock_event_generator():
    """Mock LangGraph event generator"""
    # Simulate token streaming with node attribution
    # All events in the same turn should have the same run_id
    turn_id = "turn_123"
    
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": "Hello"},
        "run_id": turn_id,
        "name": "test_node"
    })
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": " world"},
        "run_id": turn_id,
        "name": "test_node"
    })
    yield MockLangGraphEvent("on_chat_model_end", {
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        "run_id": turn_id,
        "name": "test_node"
    })
    yield MockLangGraphEvent("on_chain_end", {
        "output": {"result": "Hello world"}
    })


@pytest.mark.asyncio
async def test_event_bridge_token_streaming():
    """Test that token deltas are properly forwarded to StreamingManager"""
    streaming_manager = MockStreamingManager()
    
    # Process events through bridge
    events = []
    async for event in map_langgraph_events(
        mock_event_generator(),
        streaming_manager,
        "test_run_123",
        "test_agent"
    ):
        events.append(event)
    
    # Verify token deltas were sent
    assert len(streaming_manager.token_deltas) == 2
    assert streaming_manager.token_deltas[0]["delta"] == "Hello"
    assert streaming_manager.token_deltas[1]["delta"] == " world"
    
    # Verify completion was marked with per-turn stream ID
    assert len(streaming_manager.completions) == 1
    # Stream ID should be run_id:turn_key format
    assert "test_run_123:turn_123" in streaming_manager.completions[0]["stream_id"]
    
    # Verify events were yielded
    assert len(events) == 4


@pytest.mark.asyncio
async def test_event_bridge_no_streaming_manager():
    """Test that bridge works when no StreamingManager is provided"""
    # Process events without streaming manager
    events = []
    async for event in map_langgraph_events(
        mock_event_generator(),
        None,  # No streaming manager
        "test_run_123",
        "test_agent"
    ):
        events.append(event)
    
    # Should still yield all events
    assert len(events) == 4


@pytest.mark.asyncio
async def test_event_bridge_error_handling():
    """Test that bridge handles errors gracefully"""
    streaming_manager = MockStreamingManager()
    
    # Mock a failing broadcast
    async def failing_broadcast(*args, **kwargs):
        raise Exception("Test error")
    
    streaming_manager.broadcast_token_delta = failing_broadcast
    
    # Should not crash, just log error
    events = []
    async for event in map_langgraph_events(
        mock_event_generator(),
        streaming_manager,
        "test_run_123",
        "test_agent"
    ):
        events.append(event)
    
    # Should still yield all events despite errors
    assert len(events) == 4


if __name__ == "__main__":
    pytest.main([__file__])
