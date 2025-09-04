#!/usr/bin/env python3
"""
Test that the usage envelope is properly consumed by the telemetry tap
and doesn't leak to downstream consumers.
"""

import pytest
from unittest.mock import Mock
from core.tools.telemetry.stream_tap import telemetry_tap


class MockEvent:
    """Mock event class that mimics ModelClientStreamingChunkEvent"""
    def __init__(self, content: str, source: str, metadata: dict = None, usage: dict = None):
        self.content = content
        self.source = source
        self.metadata = metadata or {}
        self.usage = usage or {}


@pytest.mark.asyncio
async def test_usage_envelope_is_swallowed():
    """Test that the __USAGE_ENVELOPE__ chunk is consumed by the tap and not forwarded."""
    
    async def mock_stream():
        # Normal content chunks
        yield MockEvent("Hello", "test_agent")
        yield MockEvent(" world", "test_agent")
        
        # Usage envelope (should be swallowed)
        yield MockEvent("__USAGE_ENVELOPE__", "test_agent", {
            "prompt_tokens": "10",
            "completion_tokens": "15",
            "cost_estimate": "0.005",
            "model": "gpt-4",
            "provider": "openai"
        })
    
    # Create mock emit function
    mock_emit = Mock()
    
    # Wrap the stream with telemetry tap
    wrapped_stream = telemetry_tap(
        mock_stream(),
        agent_name="test_agent",
        model="gpt-4",
        provider="openai",
        emit=mock_emit
    )
    
    # Collect all yielded items
    items = []
    async for item in wrapped_stream:
        items.append(item)
    
    # Verify that only the normal content chunks were yielded
    assert len(items) == 2
    assert items[0].content == "Hello"
    assert items[1].content == " world"
    
    # Verify that the usage envelope was NOT yielded
    for item in items:
        assert item.content != "__USAGE_ENVELOPE__"
    
    # Verify telemetry was emitted with the envelope data
    mock_emit.assert_called_once()
    call_args = mock_emit.call_args
    assert call_args[0][0] == "llm_response"
    assert call_args[1]["tokens_prompt"] == 10
    assert call_args[1]["tokens_completion"] == 15
    assert call_args[1]["cost_estimate"] == 0.005
    assert call_args[1]["estimated"] is False  # Had real usage data


@pytest.mark.asyncio
async def test_usage_envelope_with_zero_tokens():
    """Test that zero tokens are handled correctly and marked as estimated."""
    
    async def mock_stream():
        yield MockEvent("Test", "test_agent")
        yield MockEvent("__USAGE_ENVELOPE__", "test_agent", {
            "prompt_tokens": "0",
            "completion_tokens": "0",
            "cost_estimate": "0.0",
            "model": "gpt-4",
            "provider": "openai"
        })
    
    mock_emit = Mock()
    
    wrapped_stream = telemetry_tap(
        mock_stream(),
        agent_name="test_agent",
        model="gpt-4",
        provider="openai",
        emit=mock_emit
    )
    
    # Collect items
    items = []
    async for item in wrapped_stream:
        items.append(item)
    
    # Verify only normal content was yielded
    assert len(items) == 1
    assert items[0].content == "Test"
    
    # Verify telemetry was emitted with estimated=True for zero tokens
    mock_emit.assert_called_once()
    call_args = mock_emit.call_args
    assert call_args[1]["tokens_prompt"] == 0
    assert call_args[1]["tokens_completion"] == 0
    assert call_args[1]["cost_estimate"] == 0.0
    assert call_args[1]["estimated"] is True  # Zero tokens = estimated


@pytest.mark.asyncio
async def test_mixed_usage_data():
    """Test that mid-stream usage data is aggregated with the final envelope."""
    
    async def mock_stream():
        # Chunk with mid-stream usage
        yield MockEvent("Hello", "test_agent", usage={
            "prompt_tokens": 5,
            "completion_tokens": 3,
            "cost_estimate": 0.002
        })
        
        # Normal chunk
        yield MockEvent(" world", "test_agent")
        
        # Final envelope with additional usage
        yield MockEvent("__USAGE_ENVELOPE__", "test_agent", {
            "prompt_tokens": "10",
            "completion_tokens": "15",
            "cost_estimate": "0.005",
            "model": "gpt-4",
            "provider": "openai"
        })
    
    mock_emit = Mock()
    
    wrapped_stream = telemetry_tap(
        mock_stream(),
        agent_name="test_agent",
        model="gpt-4",
        provider="openai",
        emit=mock_emit
    )
    
    # Collect items
    items = []
    async for item in wrapped_stream:
        items.append(item)
    
    # Verify only content chunks were yielded (envelope swallowed)
    assert len(items) == 2
    assert items[0].content == "Hello"
    assert items[1].content == " world"
    
    # Verify telemetry aggregated both mid-stream and final usage
    mock_emit.assert_called_once()
    call_args = mock_emit.call_args
    assert call_args[1]["tokens_prompt"] == 15  # 5 + 10
    assert call_args[1]["tokens_completion"] == 18  # 3 + 15
    assert call_args[1]["cost_estimate"] == 0.007  # 0.002 + 0.005
    assert call_args[1]["estimated"] is False  # Had real usage data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
