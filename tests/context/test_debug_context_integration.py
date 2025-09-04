"""
Integration test for Section 3: Debug & Context Management

Tests the integration of:
- Debug Manager with categorization
- Context Management with contextvars
- Enhanced Decorators for automatic event capture
- Context Processors for automatic context injection
"""

import pytest
import asyncio

from typing import Dict, Any
from unittest.mock import patch, MagicMock

from core.tools.logging.debug import debug
from core.tools.logging.context import WorkflowContext, AgentContext, SessionContext, get_current_context
from core.tools.logging.decorators import (
    log_workflow_events, log_workflow_events_async,
    log_node_events, log_node_events_async,
    log_agent_events, log_agent_events_async,
    log_tool_use, log_tool_use_async
)
from core.tools.logging.core.manager import get_logger


class TestDebugContextIntegration:
    """Integration tests for debug and context management components"""
    
    def setup_method(self):
        """Setup test environment"""
        # Reset context variables before each test
        from core.tools.logging.context import workflow_context, agent_context, session_context
        workflow_context.set(None)
        agent_context.set(None)
        session_context.set(None)
    
    def test_debug_manager_enabled(self):
        """Test debug manager respects log level configuration"""
        # Test with DEBUG level
        with patch.object(get_logger().config, 'log_level', 'DEBUG'):
            debug.log("test message", category="test")
            # Should emit debug event (we can't easily test the emission without mocking)
        
        # Test with INFO level (debug should be disabled)
        with patch.object(get_logger().config, 'log_level', 'INFO'):
            debug.log("test message", category="test")
            # Should not emit debug event
    
    def test_debug_categorization(self):
        """Test debug manager categorization methods"""
        with patch.object(get_logger().config, 'log_level', 'DEBUG'):
            # Test general debug
            debug.log("Processing workflow", category="workflow", workflow_name="test")
            
            # Test specialized debug methods
            debug.token_usage(prompt_tokens=100, completion_tokens=50, model="gpt-4")
            debug.tool_execution("test_tool", input_keys=["a"], output_keys=["b"])
            debug.workflow_state("test_workflow", node_count=3, current_node="designer")
            debug.agent_state("test_agent", model="gpt-4", task="test task")
    
    def test_context_managers(self):
        """Test context managers set and reset context correctly"""
        # Test workflow context
        with WorkflowContext("test_workflow", goal="test goal"):
            context = get_current_context()
            assert context["workflow_name"] == "test_workflow"
            assert context["goal"] == "test goal"
            
            # Test nested agent context
            with AgentContext("test_agent", model="gpt-4", task="test task"):
                context = get_current_context()
                assert context["workflow_name"] == "test_workflow"
                assert context["agent_name"] == "test_agent"
                assert context["model"] == "gpt-4"
                assert context["task"] == "test task"
            
            # Agent context should be cleared
            context = get_current_context()
            assert context["workflow_name"] == "test_workflow"
            assert "agent_name" not in context
        
        # Workflow context should be cleared
        context = get_current_context()
        assert context == {}
    
    def test_session_context(self):
        """Test session context manager"""
        with SessionContext("test_session", pattern_type="round_robin"):
            context = get_current_context()
            assert context["session_id"] == "test_session"
            assert context["pattern_type"] == "round_robin"
        
        # Session context should be cleared
        context = get_current_context()
        assert context == {}
    
    def test_nested_context_cleanup(self):
        """Test context cleanup with nested contexts and exceptions"""
        try:
            with WorkflowContext("outer_workflow"):
                with AgentContext("outer_agent"):
                    with WorkflowContext("inner_workflow"):
                        with AgentContext("inner_agent"):
                            # Simulate an exception
                            raise ValueError("Test exception")
        except ValueError:
            pass
        
        # All contexts should be cleaned up
        context = get_current_context()
        assert context == {}
    
    def test_sync_workflow_decorator(self):
        """Test sync workflow decorator"""
        @log_workflow_events("test_workflow")
        def test_workflow(goal: str):
            return {"result": "success", "goal": goal}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = test_workflow("test goal")
            
            # Verify workflow events were emitted
            assert mock_emit.call_count >= 2  # workflow_start and workflow_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "workflow_start" in calls
            assert "workflow_end" in calls
            
            # Verify result
            assert result["result"] == "success"
    
    def test_async_workflow_decorator(self):
        """Test async workflow decorator"""
        @log_workflow_events_async("test_workflow")
        async def test_workflow(goal: str):
            await asyncio.sleep(0.01)  # Simulate async work
            return {"result": "success", "goal": goal}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = asyncio.run(test_workflow("test goal"))
            
            # Verify workflow events were emitted
            assert mock_emit.call_count >= 2  # workflow_start and workflow_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "workflow_start" in calls
            assert "workflow_end" in calls
            
            # Verify result
            assert result["result"] == "success"
    
    def test_sync_node_decorator(self):
        """Test sync node decorator"""
        @log_node_events("test_node")
        def test_node(state: Dict[str, Any]):
            return {"output": "node_result"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = test_node({"input": "test"})
            
            # Verify node events were emitted
            assert mock_emit.call_count >= 2  # node_start and node_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "node_start" in calls
            assert "node_end" in calls
            
            # Verify result
            assert result["output"] == "node_result"
    
    def test_async_node_decorator(self):
        """Test async node decorator"""
        @log_node_events_async("test_node")
        async def test_node(state: Dict[str, Any]):
            await asyncio.sleep(0.01)  # Simulate async work
            return {"output": "node_result"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = asyncio.run(test_node({"input": "test"}))
            
            # Verify node events were emitted
            assert mock_emit.call_count >= 2  # node_start and node_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "node_start" in calls
            assert "node_end" in calls
            
            # Verify result
            assert result["output"] == "node_result"
    
    def test_sync_agent_decorator(self):
        """Test sync agent decorator"""
        @log_agent_events("test_agent")
        def test_agent(task: str, model: str = "gpt-4"):
            return {"response": "agent_response"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = test_agent("test task")
            
            # Verify agent events were emitted
            assert mock_emit.call_count >= 2  # agent_start and agent_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "agent_start" in calls
            assert "agent_end" in calls
            
            # Verify result
            assert result["response"] == "agent_response"
    
    def test_async_agent_decorator(self):
        """Test async agent decorator"""
        @log_agent_events_async("test_agent")
        async def test_agent(task: str, model: str = "gpt-4"):
            await asyncio.sleep(0.01)  # Simulate async work
            return {"response": "agent_response"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = asyncio.run(test_agent("test task"))
            
            # Verify agent events were emitted
            assert mock_emit.call_count >= 2  # agent_start and agent_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "agent_start" in calls
            assert "agent_end" in calls
            
            # Verify result
            assert result["response"] == "agent_response"
    
    def test_sync_tool_decorator(self):
        """Test sync tool decorator"""
        @log_tool_use("test_tool")
        def test_tool(input_data: str):
            return {"output": f"processed_{input_data}"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = test_tool("test_input")
            
            # Verify tool events were emitted
            assert mock_emit.call_count >= 2  # tool_start and tool_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "tool_start" in calls
            assert "tool_end" in calls
            
            # Verify result
            assert result["output"] == "processed_test_input"
    
    def test_async_tool_decorator(self):
        """Test async tool decorator"""
        @log_tool_use_async("test_tool")
        async def test_tool(input_data: str):
            await asyncio.sleep(0.01)  # Simulate async work
            return {"output": f"processed_{input_data}"}
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = asyncio.run(test_tool("test_input"))
            
            # Verify tool events were emitted
            assert mock_emit.call_count >= 2  # tool_start and tool_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "tool_start" in calls
            assert "tool_end" in calls
            
            # Verify result
            assert result["output"] == "processed_test_input"
    
    def test_decorator_error_handling(self):
        """Test decorators handle exceptions correctly"""
        @log_workflow_events("error_workflow")
        def error_workflow():
            raise ValueError("Test error")
        
        # Mock logger.emit to capture events
        with patch.object(get_logger(), 'emit') as mock_emit:
            with pytest.raises(ValueError, match="Test error"):
                error_workflow()
            
            # Verify error events were emitted
            assert mock_emit.call_count >= 2  # workflow_start and workflow_end
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "workflow_start" in calls
            assert "workflow_end" in calls
            
            # Verify workflow_end has error information
            workflow_end_call = None
            for call in mock_emit.call_args_list:
                if call[0][0] == "workflow_end":
                    workflow_end_call = call
                    break
            
            assert workflow_end_call is not None
            assert workflow_end_call[1]["success"] is False
            assert "Test error" in workflow_end_call[1]["error"]
    
    def test_context_injection_integration(self):
        """Test that context is automatically injected into events"""
        with WorkflowContext("test_workflow", goal="test goal"):
            with AgentContext("test_agent", model="gpt-4"):
                # Mock logger.emit to capture the event data
                with patch.object(get_logger(), 'emit') as mock_emit:
                    debug.log("test message", category="test")
                    
                    # Verify debug event was emitted
                    assert mock_emit.call_count == 1
                    call_args = mock_emit.call_args
                    assert call_args[0][0] == "debug"
                    
                    # Verify context was injected into the event data
                    event_data = call_args[1]
                    assert event_data["workflow_name"] == "test_workflow"
                    assert event_data["goal"] == "test goal"
                    assert event_data["agent_name"] == "test_agent"
                    assert event_data["model"] == "gpt-4"
                    assert event_data["message"] == "test message"
                    assert event_data["category"] == "test"
    
    def test_complex_integration_scenario(self):
        """Test complex integration scenario with multiple components"""
        @log_workflow_events("complex_workflow")
        def complex_workflow():
            with WorkflowContext("complex_workflow", goal="complex goal"):
                with AgentContext("complex_agent", model="gpt-4"):
                    debug.log("Starting complex operation", category="workflow")
                    
                    @log_tool_use("complex_tool")
                    def complex_tool():
                        debug.log("Tool execution", category="tool")
                        return {"tool_result": "success"}
                    
                    result = complex_tool()
                    debug.log("Complex operation completed", category="workflow")
                    return result
        
        # Mock logger.emit to capture all events
        with patch.object(get_logger(), 'emit') as mock_emit:
            result = complex_workflow()
            
            # Verify multiple events were emitted
            assert mock_emit.call_count >= 6  # workflow_start, debug, tool_start, debug, tool_end, workflow_end
            
            # Verify result
            assert result["tool_result"] == "success"
            
            # Verify event types
            calls = [call[0][0] for call in mock_emit.call_args_list]
            assert "workflow_start" in calls
            assert "workflow_end" in calls
            assert "tool_start" in calls
            assert "tool_end" in calls
            assert calls.count("debug") >= 3  # Multiple debug events
    
    def test_debug_exception_safety(self):
        """Test that debug logging failures don't break the main flow"""
        # Mock logger.emit to raise an exception
        with patch.object(get_logger(), 'emit', side_effect=Exception("Test exception")):
            # This should not raise an exception
            debug.log("test message", category="test")
            
            # The debug call should complete without error
            # (exception is caught and logged to stderr)


if __name__ == "__main__":
    pytest.main([__file__]) 