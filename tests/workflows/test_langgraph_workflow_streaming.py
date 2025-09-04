#!/usr/bin/env python3
"""
Integration test: LangGraph workflow executor with streaming bridge
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from core.workflows.default.workflow_executor import WorkflowExecutor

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


class MockConfigLoader:
    """Mock config loader for testing"""
    
    def load_workflow(self, workflow_name):
        config = Mock()
        config.nodes = []
        config.agents = {}
        config.description = "Test workflow"
        config.version = "1.0"
        config.plugins = []  # Empty plugins list
        return config


class MockLangGraphGraph:
    """Mock LangGraph graph for testing"""
    
    def astream_events(self, initial_state, config=None):
        """Mock event stream"""
        async def event_generator():
            # Simulate token streaming events with proper structure
            turn_id = "test_turn_123"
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
        
        return event_generator()


class MockLangGraphEvent:
    """Mock LangGraph event for testing"""
    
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


@pytest.mark.asyncio
async def test_workflow_executor_streaming_integration():
    """Test that workflow executor properly integrates with streaming bridge"""
    
    # Create mock components
    config_loader = MockConfigLoader()
    streaming_manager = MockStreamingManager()
    
    # Create executor with streaming manager
    executor = WorkflowExecutor(config_loader, streaming_manager=streaming_manager)
    
    # Mock the graph building
    with pytest.MonkeyPatch().context() as m:
        m.setattr("core.workflows.default.workflow_executor.build_simple_graph", 
                  lambda *args, **kwargs: MockLangGraphGraph())
        
        # Mock other dependencies
        m.setattr("core.workflows.default.workflow_executor.start_consumer", 
                  AsyncMock())
        m.setattr("core.workflows.default.workflow_executor.register_thread", 
                  Mock())
        
        # Execute workflow
        results = []
        async for result in executor.execute_langgraph_workflow(
            "test_workflow",
            {"user_request": "Say hello"},
            timeout=10.0
        ):
            results.append(result)
    
    # Verify streaming worked
    assert len(streaming_manager.token_deltas) == 2, "Should have received 2 token deltas"
    assert streaming_manager.token_deltas[0]["delta"] == "Hello"
    assert streaming_manager.token_deltas[1]["delta"] == " world"
    
    # Verify completion was marked
    assert len(streaming_manager.completions) == 1, "Should have marked completion"
    
    # Verify final state was yielded
    assert len(results) == 1, "Should have yielded final state"
    assert results[0]["result"] == "Hello world"


@pytest.mark.asyncio
async def test_workflow_executor_no_streaming_manager():
    """Test that executor works without streaming manager"""
    
    config_loader = MockConfigLoader()
    executor = WorkflowExecutor(config_loader, streaming_manager=None)
    
    with pytest.MonkeyPatch().context() as m:
        m.setattr("core.workflows.default.workflow_executor.build_simple_graph", 
                  lambda *args, **kwargs: MockLangGraphGraph())
        m.setattr("core.workflows.default.workflow_executor.start_consumer", 
                  AsyncMock())
        m.setattr("core.workflows.default.workflow_executor.register_thread", 
                  Mock())
        
        # Should work without streaming manager
        results = []
        async for result in executor.execute_langgraph_workflow(
            "test_workflow",
            {"user_request": "Say hello"},
            timeout=10.0
        ):
            results.append(result)
    
    # Should still yield final state
    assert len(results) == 1
    assert results[0]["result"] == "Hello world"


if __name__ == "__main__":
    pytest.main([__file__])
