#!/usr/bin/env python3
"""
Test LangGraph critical fixes: attribution, per-turn streams, usage metadata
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
        self.drop_count = 0
    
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
    """Mock LangGraph event with proper structure"""
    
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


async def mock_multi_node_workflow():
    """Mock workflow with multiple LLM nodes speaking"""
    # Node 1: Writer node
    writer_turn = "writer_turn_456"
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": "Hello"},
        "run_id": writer_turn,
        "name": "writer_node"
    })
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": " world"},
        "run_id": writer_turn,
        "name": "writer_node"
    })
    yield MockLangGraphEvent("on_chat_model_end", {
        "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
        "run_id": writer_turn,
        "name": "writer_node"
    })
    
    # Node 2: Editor node (concurrent)
    editor_turn = "editor_turn_789"
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": "Edit"},
        "run_id": editor_turn,
        "name": "editor_node"
    })
    yield MockLangGraphEvent("on_chat_model_stream", {
        "delta": {"content": " text"},
        "run_id": editor_turn,
        "name": "editor_node"
    })
    yield MockLangGraphEvent("on_chat_model_end", {
        "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
        "run_id": editor_turn,
        "name": "editor_node"
    })
    
    # Workflow completion
    yield MockLangGraphEvent("on_chain_end", {
        "output": {"result": "Hello world edited"}
    })


@pytest.mark.asyncio
async def test_critical_fix_1_attribution_granularity():
    """Test that tokens are attributed to individual nodes, not workflow"""
    streaming_manager = MockStreamingManager()
    
    # Process multi-node workflow
    events = []
    async for event in map_langgraph_events(
        mock_multi_node_workflow(),
        streaming_manager,
        "test_run_123",
        "fallback_workflow"
    ):
        events.append(event)
    
    # Verify we got deltas from both nodes
    assert len(streaming_manager.token_deltas) == 4
    
    # Check attribution - should use node names, not workflow name
    node_names = set(delta["sender"] for delta in streaming_manager.token_deltas)
    assert "writer_node" in node_names, "Writer node should be attributed"
    assert "editor_node" in node_names, "Editor node should be attributed"
    assert "fallback_workflow" not in node_names, "Should not use fallback workflow name"


@pytest.mark.asyncio
async def test_critical_fix_2_stable_stream_id_per_turn():
    """Test that each LLM turn gets its own stable stream ID"""
    streaming_manager = MockStreamingManager()
    
    # Process multi-node workflow
    async for event in map_langgraph_events(
        mock_multi_node_workflow(),
        streaming_manager,
        "test_run_123",
        "fallback_workflow"
    ):
        pass
    
    # Verify we have two distinct stream IDs (one per LLM turn)
    stream_ids = set(completion["stream_id"] for completion in streaming_manager.completions)
    assert len(stream_ids) == 2, "Should have 2 distinct stream IDs"
    
    # Check stream ID format: run_id:turn_key
    for stream_id in stream_ids:
        assert "test_run_123:" in stream_id, "Stream ID should include run_id prefix"
        assert any(turn in stream_id for turn in ["writer_turn_456", "editor_turn_789"]), \
            "Stream ID should include turn identifier"


@pytest.mark.asyncio
async def test_critical_fix_3_usage_metadata_extraction():
    """Test that usage metadata is properly extracted and passed to complete()"""
    streaming_manager = MockStreamingManager()
    
    # Process workflow
    async for event in map_langgraph_events(
        mock_multi_node_workflow(),
        streaming_manager,
        "test_run_123",
        "fallback_workflow"
    ):
        pass
    
    # Verify completions have usage metadata
    assert len(streaming_manager.completions) == 2
    
    # Check writer node completion
    writer_completion = next(c for c in streaming_manager.completions 
                           if c["agent_name"] == "writer_node")
    assert "usage" in writer_completion["final_meta"]
    usage = writer_completion["final_meta"]["usage"]
    assert usage["prompt_tokens"] == 5
    assert usage["completion_tokens"] == 2
    assert usage["total_tokens"] == 7
    
    # Check editor node completion
    editor_completion = next(c for c in streaming_manager.completions 
                           if c["agent_name"] == "editor_node")
    assert "usage" in editor_completion["final_meta"]
    usage = editor_completion["final_meta"]["usage"]
    assert usage["prompt_tokens"] == 3
    assert usage["completion_tokens"] == 2
    assert usage["total_tokens"] == 5


@pytest.mark.asyncio
async def test_critical_fix_4_defensive_delta_extraction():
    """Test that delta extraction handles different provider formats"""
    streaming_manager = MockStreamingManager()
    
    # Test different delta formats
    async def mixed_format_events():
        # OpenAI format
        yield MockLangGraphEvent("on_chat_model_stream", {
            "delta": {"content": "Hello"},
            "name": "openai_node"
        })
        
        # Anthropic format (chunk)
        yield MockLangGraphEvent("on_chat_model_stream", {
            "chunk": {"content": " world"},
            "name": "anthropic_node"
        })
        
        # Array format
        yield MockLangGraphEvent("on_chat_model_stream", {
            "delta": [{"text": " array"}],
            "name": "array_node"
        })
        
        # End events
        yield MockLangGraphEvent("on_chat_model_end", {"name": "openai_node"})
        yield MockLangGraphEvent("on_chat_model_end", {"name": "anthropic_node"})
        yield MockLangGraphEvent("on_chat_model_end", {"name": "array_node"})
    
    # Process events
    async for event in map_langgraph_events(
        mixed_format_events(),
        streaming_manager,
        "test_run_123",
        "fallback_workflow"
    ):
        pass
    
    # Verify all formats were extracted
    deltas = [d["delta"] for d in streaming_manager.token_deltas]
    assert "Hello" in deltas
    assert " world" in deltas
    assert " array" in deltas


@pytest.mark.asyncio
async def test_critical_fix_5_fallback_attribution():
    """Test fallback attribution when node names aren't available"""
    streaming_manager = MockStreamingManager()
    
    # Events without node names
    async def no_name_events():
        yield MockLangGraphEvent("on_chat_model_stream", {
            "delta": {"content": "Fallback"}
        })
        yield MockLangGraphEvent("on_chat_model_end", {})
    
    # Process events
    async for event in map_langgraph_events(
        no_name_events(),
        streaming_manager,
        "test_run_123",
        "fallback_workflow"
    ):
        pass
    
    # Should use fallback name
    assert len(streaming_manager.token_deltas) == 1
    assert streaming_manager.token_deltas[0]["sender"] == "fallback_workflow"


if __name__ == "__main__":
    pytest.main([__file__])
