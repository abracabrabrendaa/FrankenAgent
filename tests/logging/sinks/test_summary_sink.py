#!/usr/bin/env python3
"""
Test SummarySink functionality with real assertions
"""

import pytest
import time
from unittest.mock import Mock, patch
from core.tools.logging.sinks.summary_sink import SummarySink


class TestSummarySink:
    """Test SummarySink functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.sink = SummarySink()
        self.captured_events = []
        
        # Mock logger to capture events
        self.mock_logger = Mock()
        self.mock_logger.emit = self.capture_event
        
    def capture_event(self, event_type, **kwargs):
        """Capture emitted events for testing"""
        event_data = {"type": event_type, **kwargs}
        self.captured_events.append(event_data)
    
    def test_workflow_start_collection(self):
        """Test that workflow start events are properly collected"""
        workflow_start_event = {
            "kind": "workflow_start",
            "workflow_name": "test_workflow",
            "goal": "Test goal",
            "node_count": 5
        }
        
        self.sink.handle(workflow_start_event)
        
        # Verify workflow data was collected
        assert "test_workflow" in self.sink._workflow_data
        workflow_data = self.sink._workflow_data["test_workflow"]
        assert workflow_data["workflow_name"] == "test_workflow"
        assert workflow_data["goal"] == "Test goal"
        assert workflow_data["node_count"] == 5
        assert workflow_data["start_time"] is not None
        assert workflow_data["agent_runs"] == []
        assert workflow_data["errors"] == []
    
    def test_agent_run_collection(self):
        """Test that agent run events are properly collected"""
        # Start workflow first
        workflow_start_event = {
            "kind": "workflow_start",
            "workflow_name": "test_workflow",
            "goal": "Test goal",
            "node_count": 3
        }
        self.sink.handle(workflow_start_event)
        
        # Add agent run
        agent_run_event = {
            "kind": "agent_run",
            "agent_name": "test_agent",
            "task": "Test task",
            "success": True,
            "duration_ms": 1500,
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.002,
            "model": "gpt-4"
        }
        self.sink.handle(agent_run_event)
        
        # Verify agent run was collected
        workflow_data = self.sink._workflow_data["test_workflow"]
        assert len(workflow_data["agent_runs"]) == 1
        
        agent_run = workflow_data["agent_runs"][0]
        assert agent_run["agent_name"] == "test_agent"
        assert agent_run["task"] == "Test task"
        assert agent_run["success"] is True
        assert agent_run["duration_ms"] == 1500
        assert agent_run["tokens_prompt"] == 100
        assert agent_run["tokens_completion"] == 50
        assert agent_run["cost_estimate"] == 0.002
        assert agent_run["model"] == "gpt-4"
    
    def test_error_collection(self):
        """Test that error events are properly collected"""
        # Start workflow first
        workflow_start_event = {
            "kind": "workflow_start",
            "workflow_name": "test_workflow",
            "goal": "Test goal",
            "node_count": 3
        }
        self.sink.handle(workflow_start_event)
        
        # Add error
        error_event = {
            "kind": "error",
            "node_name": "test_node",
            "node_type": "agent",
            "error_message": "Test error occurred"
        }
        self.sink.handle(error_event)
        
        # Verify error was collected
        workflow_data = self.sink._workflow_data["test_workflow"]
        assert len(workflow_data["errors"]) == 1
        
        error = workflow_data["errors"][0]
        assert error["node_name"] == "test_node"
        assert error["node_type"] == "agent"
        assert error["error_message"] == "Test error occurred"
        assert error["timestamp"] is not None
    
    def test_workflow_summary_generation(self):
        """Test that workflow summary is generated correctly"""
        with patch('core.tools.logging.core.manager.get_logger', return_value=self.mock_logger):
            # Start workflow
            workflow_start_event = {
                "kind": "workflow_start",
                "workflow_name": "test_workflow",
                "goal": "Test goal",
                "node_count": 3
            }
            self.sink.handle(workflow_start_event)
            
            # Add multiple agent runs
            agent_runs = [
                {
                    "kind": "agent_run",
                    "agent_name": "agent1",
                    "task": "Task 1",
                    "success": True,
                    "duration_ms": 1000,
                    "tokens_prompt": 50,
                    "tokens_completion": 25,
                    "cost_estimate": 0.001,
                    "model": "gpt-4"
                },
                {
                    "kind": "agent_run",
                    "agent_name": "agent2",
                    "task": "Task 2",
                    "success": False,
                    "duration_ms": 2000,
                    "tokens_prompt": 75,
                    "tokens_completion": 0,
                    "cost_estimate": 0.0015,
                    "model": "gpt-4"
                }
            ]
            
            for run in agent_runs:
                self.sink.handle(run)
            
            # Add an error
            error_event = {
                "kind": "error",
                "node_name": "agent2",
                "node_type": "agent",
                "error_message": "Task failed"
            }
            self.sink.handle(error_event)
            
            # End workflow
            workflow_end_event = {
                "kind": "workflow_end",
                "workflow_name": "test_workflow",
                "success": False,
                "duration_ms": 5000
            }
            self.sink.handle(workflow_end_event)
            
            # Verify workflow_summary event was emitted
            assert len(self.captured_events) == 1
            summary_event = self.captured_events[0]
            assert summary_event["type"] == "workflow_summary"
            
            # Verify summary data
            summary = summary_event["summary"]
            assert summary["workflow_name"] == "test_workflow"
            assert summary["goal"] == "Test goal"
            assert summary["total_agent_runs"] == 2
            assert summary["successful_runs"] == 1
            assert summary["failed_runs"] == 1
            assert summary["total_errors"] == 1
            assert summary["success"] is False
            assert summary["duration_ms"] == 5000
            
            # Verify token usage
            token_usage = summary["token_usage"]
            assert token_usage["total_tokens"] == 150  # 50+25 + 75+0
            assert token_usage["total_cost"] == 0.0025  # 0.001 + 0.0015
            
            # Verify agent run summary
            agent_summary = summary["agent_run_summary"]
            assert len(agent_summary) == 2
            assert agent_summary[0]["agent_name"] == "agent1"
            assert agent_summary[0]["success"] is True
            assert agent_summary[1]["agent_name"] == "agent2"
            assert agent_summary[1]["success"] is False
    
    def test_missing_token_tracker_handling(self):
        """Test that missing token tracker module is handled gracefully"""
        with patch('core.tools.logging.core.manager.get_logger', return_value=self.mock_logger):
            # Start and end workflow without agent runs
            workflow_start_event = {
                "kind": "workflow_start",
                "workflow_name": "simple_workflow",
                "goal": "Simple test",
                "node_count": 1
            }
            self.sink.handle(workflow_start_event)
            
            workflow_end_event = {
                "kind": "workflow_end",
                "workflow_name": "simple_workflow",
                "success": True,
                "duration_ms": 1000
            }
            self.sink.handle(workflow_end_event)
            
            # Verify summary was still generated
            assert len(self.captured_events) == 1
            summary_event = self.captured_events[0]
            assert summary_event["type"] == "workflow_summary"
            
            # Verify token usage defaults to 0 when tracker unavailable
            summary = summary_event["summary"]
            token_usage = summary["token_usage"]
            assert token_usage["total_tokens"] == 0
            assert token_usage["total_cost"] == 0.0
    
    def test_duplicate_workflow_end_handling(self):
        """Test that duplicate workflow end events don't generate multiple summaries"""
        with patch('core.tools.logging.core.manager.get_logger', return_value=self.mock_logger):
            # Start workflow
            workflow_start_event = {
                "kind": "workflow_start",
                "workflow_name": "test_workflow",
                "goal": "Test goal",
                "node_count": 1
            }
            self.sink.handle(workflow_start_event)
            
            # End workflow twice
            workflow_end_event = {
                "kind": "workflow_end",
                "workflow_name": "test_workflow",
                "success": True,
                "duration_ms": 1000
            }
            self.sink.handle(workflow_end_event)
            self.sink.handle(workflow_end_event)  # Duplicate
            
            # Verify only one summary was generated
            assert len(self.captured_events) == 1
            assert self.captured_events[0]["type"] == "workflow_summary"
    
    def test_workflow_without_start_event(self):
        """Test that workflow end without start is handled gracefully"""
        with patch('core.tools.logging.core.manager.get_logger', return_value=self.mock_logger):
            # Try to end workflow without starting it
            workflow_end_event = {
                "kind": "workflow_end",
                "workflow_name": "unknown_workflow",
                "success": True,
                "duration_ms": 1000
            }
            
            # Should not crash
            self.sink.handle(workflow_end_event)
            
            # No summary should be generated
            assert len(self.captured_events) == 0
    
    def test_agent_run_without_workflow(self):
        """Test that agent run without workflow context is ignored"""
        # Try to add agent run without workflow start
        agent_run_event = {
            "kind": "agent_run",
            "agent_name": "test_agent",
            "task": "Test task",
            "success": True,
            "duration_ms": 1000,
            "tokens_prompt": 50,
            "tokens_completion": 25,
            "cost_estimate": 0.001,
            "model": "gpt-4"
        }
        
        # Should not crash
        self.sink.handle(agent_run_event)
        
        # No workflow data should be created
        assert len(self.sink._workflow_data) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
