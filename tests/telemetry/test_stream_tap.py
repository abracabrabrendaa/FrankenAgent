#!/usr/bin/env python3
"""
Test the telemetry tap functionality.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from core.tools.telemetry.stream_tap import telemetry_tap, _get_usage


class TestStreamTap:
    """Test the telemetry tap functionality."""
    
    @pytest.mark.asyncio
    async def test_telemetry_tap_passes_through_stream_unchanged(self):
        """Test that the telemetry tap yields all events unchanged."""
        # Create a mock async generator
        async def mock_stream():
            yield "chunk1"
            yield "chunk2"
            yield "chunk3"
        
        # Create a mock emit function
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
        
        # Verify all items were passed through unchanged
        assert items == ["chunk1", "chunk2", "chunk3"]
        
        # Verify telemetry was emitted once at the end
        mock_emit.assert_called_once()
        call_args = mock_emit.call_args
        assert call_args[0][0] == "llm_response"
        assert call_args[1]["agent_name"] == "test_agent"
        assert call_args[1]["model"] == "gpt-4"
        assert call_args[1]["provider"] == "openai"
        assert call_args[1]["status"] == "success"
        assert call_args[1]["estimated"] is True  # No usage data in test chunks
    
    @pytest.mark.asyncio
    async def test_telemetry_tap_collects_usage_data(self):
        """Test that the telemetry tap collects usage data from stream events."""
        # Create mock events with usage data
        class MockEvent:
            def __init__(self, content, usage=None):
                self.content = content
                self.usage = usage
        
        async def mock_stream():
            yield MockEvent("chunk1", {"prompt_tokens": 10, "completion_tokens": 5, "cost_estimate": 0.001})
            yield MockEvent("chunk2", {"prompt_tokens": 0, "completion_tokens": 8, "cost_estimate": 0.002})
            yield MockEvent("chunk3", {"prompt_tokens": 0, "completion_tokens": 3, "cost_estimate": 0.001})
        
        # Create a mock emit function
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
        
        # Verify all items were passed through unchanged
        assert len(items) == 3
        assert items[0].content == "chunk1"
        assert items[1].content == "chunk2"
        assert items[2].content == "chunk3"
        
        # Verify telemetry was emitted with aggregated usage data
        mock_emit.assert_called_once()
        call_args = mock_emit.call_args
        assert call_args[0][0] == "llm_response"
        assert call_args[1]["tokens_prompt"] == 10
        assert call_args[1]["tokens_completion"] == 16
        assert call_args[1]["cost_estimate"] == 0.004
        assert call_args[1]["estimated"] is False  # Had real usage data
    
    @pytest.mark.asyncio
    async def test_telemetry_tap_handles_usage_envelope(self):
        """Test that the telemetry tap handles the special usage envelope format."""
        # Create mock events with usage envelope
        class MockEvent:
            def __init__(self, content, metadata=None):
                self.content = content
                self.metadata = metadata or {}
        
        async def mock_stream():
            yield MockEvent("chunk1")
            yield MockEvent("chunk2")
            yield MockEvent("__USAGE_ENVELOPE__", {
                "prompt_tokens": "15",
                "completion_tokens": "20",
                "cost_estimate": "0.005",
                "model": "gpt-4",
                "provider": "openai"
            })
        
        # Create a mock emit function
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
        
        # Verify all items were passed through unchanged
        assert len(items) == 3
        
        # Verify telemetry was emitted with usage envelope data
        mock_emit.assert_called_once()
        call_args = mock_emit.call_args
        assert call_args[0][0] == "llm_response"
        assert call_args[1]["tokens_prompt"] == 15
        assert call_args[1]["tokens_completion"] == 20
        assert call_args[1]["cost_estimate"] == 0.005
        assert call_args[1]["estimated"] is False
    
    def test_get_usage_with_dict_like(self):
        """Test _get_usage with dict-like objects."""
        class MockDictLike:
            def get(self, key, default=None):
                if key == "prompt_tokens":
                    return 10
                elif key == "completion_tokens":
                    return 5
                elif key == "cost_estimate":
                    return 0.001
                return default
        
        event = Mock()
        event.usage = MockDictLike()
        
        usage = _get_usage(event)
        assert usage["prompt_tokens"] == 10
        assert usage["completion_tokens"] == 5
        assert usage["cost_estimate"] == 0.001
    
    def test_get_usage_with_attributes(self):
        """Test _get_usage with attribute-style objects."""
        class MockAttrLike:
            def __init__(self):
                self.prompt_tokens = 12
                self.completion_tokens = 8
                self.cost_estimate = 0.002
        
        event = Mock()
        event.usage = MockAttrLike()
        
        usage = _get_usage(event)
        assert usage["prompt_tokens"] == 12
        assert usage["completion_tokens"] == 8
        assert usage["cost_estimate"] == 0.002
    
    def test_get_usage_returns_none_for_no_usage(self):
        """Test _get_usage returns None when no usage data is present."""
        event = Mock()
        event.usage = None
        
        usage = _get_usage(event)
        assert usage is None
        
        # Test with empty usage object that has no meaningful data
        event.usage = {"prompt_tokens": None, "completion_tokens": None, "cost_estimate": None}
        usage = _get_usage(event)
        assert usage is None

    @pytest.mark.asyncio
    async def test_usage_envelope_seen(self):
        """Test that usage envelope metadata is properly captured by telemetry tap."""
        async def gen():
            from core.autogen_adopt._group_chat.messages import ModelClientStreamingChunkEvent
            yield ModelClientStreamingChunkEvent(source="t", content="hello ")
            yield ModelClientStreamingChunkEvent(source="t", content="world")
            yield ModelClientStreamingChunkEvent(
                source="t",
                content="__USAGE_ENVELOPE__",
                metadata={
                    "prompt_tokens": "12",
                    "completion_tokens": "34",
                    "cost_estimate": "0.001",
                    "model": "deepseek-chat",
                    "provider": "deepseek",
                },
            )

        logs = []
        def emit(evt, **kw): logs.append((evt, kw))

        async for _ in telemetry_tap(gen(), agent_name="t", model="deepseek-chat",
                                     provider="deepseek", emit=emit):
            pass

        # assert final log captured provider numbers
        evt, kw = logs[-1]
        assert evt == "llm_response"
        assert kw["tokens_prompt"] == 12
        assert kw["tokens_completion"] == 34
        assert kw["estimated"] is False or kw["final_provider_tokens"] == 34


if __name__ == "__main__":
    pytest.main([__file__])
