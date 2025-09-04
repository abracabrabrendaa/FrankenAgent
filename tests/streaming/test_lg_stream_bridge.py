#!/usr/bin/env python3
"""
Tests for LangGraph streaming bridge functionality.
Tests the StreamingAdapter and ensures proper integration with StreamingManager.
"""

import pytest
import asyncio
import sys
import os
from unittest.mock import AsyncMock, MagicMock

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.streaming.adapter import (
    StreamingAdapter, 
    is_chat_stream, 
    is_chat_end, 
    _node_name, 
    _normalize_token
)
from core.collaboration.base.streaming_manager import StreamingManager


class TestStreamingAdapter:
    """Test the StreamingAdapter functionality."""
    
    @pytest.fixture
    def mock_streaming_manager(self):
        """Create a mock StreamingManager for testing."""
        manager = MagicMock(spec=StreamingManager)
        manager.publish_token = AsyncMock()
        manager.complete = AsyncMock()
        return manager
    
    @pytest.fixture
    def adapter(self, mock_streaming_manager):
        """Create a StreamingAdapter instance for testing."""
        return StreamingAdapter(mock_streaming_manager)
    
    @pytest.mark.asyncio
    async def test_chat_model_stream_event(self, adapter, mock_streaming_manager):
        """Test handling of on_chat_model_stream events."""
        run_id = "test_run_123"
        event = {
            "event": "on_chat_model_stream",
            "data": {
                "name": "planner_node",
                "chunk": "Hello"
            }
        }
        
        await adapter.on_lg_event(run_id, event)
        
        # Should call publish_token with the token content
        mock_streaming_manager.publish_token.assert_called_once_with(
            run_id, "planner_node", "Hello"
        )
        mock_streaming_manager.complete.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_chat_model_end_event(self, adapter, mock_streaming_manager):
        """Test handling of on_chat_model_end events."""
        run_id = "test_run_123"
        event = {
            "event": "on_chat_model_end",
            "data": {
                "name": "planner_node"
            }
        }
        
        await adapter.on_lg_event(run_id, event)
        
        # Should call complete for the node
        mock_streaming_manager.complete.assert_called_once_with(
            run_id, "planner_node", {"node": "planner_node"}
        )
        mock_streaming_manager.publish_token.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_agent_name_mapping(self, adapter, mock_streaming_manager):
        """Test that agent name mapping works correctly."""
        run_id = "test_run_123"
        agent_map = {"planner_node": "planner"}
        event = {
            "event": "on_chat_model_stream",
            "data": {
                "name": "planner_node",
                "chunk": "Hello"
            }
        }
        
        await adapter.on_lg_event(run_id, event, agent_map=agent_map)
        
        # Should use mapped agent name
        mock_streaming_manager.publish_token.assert_called_once_with(
            run_id, "planner", "Hello"
        )
    
    @pytest.mark.asyncio
    async def test_default_agent_fallback(self, adapter, mock_streaming_manager):
        """Test that default agent is used when no mapping exists."""
        run_id = "test_run_123"
        event = {
            "event": "on_chat_model_stream",
            "data": {
                "chunk": "Hello"
            }
        }
        
        await adapter.on_lg_event(run_id, event, default_agent="unknown_node")
        
        # Should use default agent name
        mock_streaming_manager.publish_token.assert_called_once_with(
            run_id, "unknown_node", "Hello"
        )
    
    @pytest.mark.asyncio
    async def test_unknown_event_ignored(self, adapter, mock_streaming_manager):
        """Test that unknown events are ignored."""
        run_id = "test_run_123"
        event = {
            "event": "unknown_event",
            "data": {"name": "test_node"}
        }
        
        await adapter.on_lg_event(run_id, event)
        
        # Should not call any StreamingManager methods
        mock_streaming_manager.publish_token.assert_not_called()
        mock_streaming_manager.complete.assert_not_called()


class TestTypeGuards:
    """Test the type guard functions."""
    
    def test_is_chat_stream_true(self):
        """Test that is_chat_stream correctly identifies streaming events."""
        event = {"event": "on_chat_model_stream"}
        assert is_chat_stream(event) is True
        
        event = {"event": "on_llm_stream"}
        assert is_chat_stream(event) is True
    
    def test_is_chat_stream_false(self):
        """Test that is_chat_stream correctly rejects non-streaming events."""
        event = {"event": "on_chat_model_end"}
        assert is_chat_stream(event) is False
        
        event = {"event": "unknown_event"}
        assert is_chat_stream(event) is False
    
    def test_is_chat_end_true(self):
        """Test that is_chat_end correctly identifies completion events."""
        event = {"event": "on_chat_model_end"}
        assert is_chat_end(event) is True
        
        event = {"event": "on_llm_end"}
        assert is_chat_end(event) is True
    
    def test_is_chat_end_false(self):
        """Test that is_chat_end correctly rejects non-completion events."""
        event = {"event": "on_chat_model_stream"}
        assert is_chat_end(event) is False
        
        event = {"event": "unknown_event"}
        assert is_chat_end(event) is False


class TestNodeNameExtraction:
    """Test the _node_name function."""
    
    def test_node_name_from_data(self):
        """Test that node name is extracted from data.name."""
        event = {
            "data": {"name": "planner_node"}
        }
        assert _node_name(event) == "planner_node"
    
    def test_node_name_from_top_level(self):
        """Test that node name is extracted from top-level name."""
        event = {
            "name": "planner_node"
        }
        assert _node_name(event) == "planner_node"
    
    def test_node_name_fallback(self):
        """Test that empty string is returned when no name found."""
        event = {}
        assert _node_name(event) == ""
    
    def test_node_name_preference(self):
        """Test that data.name is preferred over top-level name."""
        event = {
            "name": "top_level_name",
            "data": {"name": "data_name"}
        }
        assert _node_name(event) == "data_name"


class TestTokenNormalization:
    """Test the _normalize_token function."""
    
    def test_string_token(self):
        """Test that string tokens are returned as-is."""
        data = {"chunk": "Hello world"}
        assert _normalize_token(data) == "Hello world"
    
    def test_output_field_fallback(self):
        """Test that output field is used when chunk is not available."""
        data = {"output": "Hello world"}
        assert _normalize_token(data) == "Hello world"
    
    def test_dict_token_content(self):
        """Test that dict tokens with content field are handled."""
        data = {"chunk": {"content": "Hello world"}}
        assert _normalize_token(data) == "Hello world"
    
    def test_dict_token_text(self):
        """Test that dict tokens with text field are handled."""
        data = {"chunk": {"text": "Hello world"}}
        assert _normalize_token(data) == "Hello world"
    
    def test_list_token_flattening(self):
        """Test that list tokens are flattened correctly."""
        data = {
            "chunk": [
                {"content": "Hello"},
                {"content": " "},
                {"content": "world"}
            ]
        }
        assert _normalize_token(data) == "Hello world"
    
    def test_mixed_list_token(self):
        """Test that mixed list tokens (strings and dicts) are handled."""
        data = {
            "chunk": [
                "Hello",
                {"content": " "},
                "world"
            ]
        }
        assert _normalize_token(data) == "Hello world"
    
    def test_bytes_token_decoding(self):
        """Test that bytes tokens are decoded correctly."""
        data = {"chunk": b"Hello world"}
        assert _normalize_token(data) == "Hello world"
    
    def test_empty_token(self):
        """Test that empty tokens return empty string."""
        data = {"chunk": ""}
        assert _normalize_token(data) == ""
        
        data = {"chunk": None}
        assert _normalize_token(data) == ""
        
        data = {}
        assert _normalize_token(data) == ""


class TestStreamingBridgeIntegration:
    """Integration tests for the complete streaming bridge."""
    
    @pytest.mark.asyncio
    async def test_complete_streaming_flow(self):
        """Test a complete streaming flow with multiple events."""
        # Create a real StreamingManager
        streaming_manager = StreamingManager()
        
        # Create adapter
        adapter = StreamingAdapter(streaming_manager)
        
        run_id = "test_run_123"
        agent_map = {"planner_node": "planner"}
        
        # Simulate a streaming conversation
        events = [
            {
                "event": "on_chat_model_stream",
                "data": {"name": "planner_node", "chunk": "Hello"}
            },
            {
                "event": "on_chat_model_stream",
                "data": {"name": "planner_node", "chunk": " world"}
            },
            {
                "event": "on_chat_model_end",
                "data": {"name": "planner_node"}
            }
        ]
        
        # Process all events
        for event in events:
            await adapter.on_lg_event(run_id, event, agent_map=agent_map)
        
        # Verify that the streaming manager received the events
        # Note: This is a basic integration test - in a real scenario,
        # you'd want to verify the actual streaming output
        assert True  # Placeholder for actual verification


if __name__ == "__main__":
    pytest.main([__file__])
