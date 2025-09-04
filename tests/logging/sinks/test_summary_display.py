#!/usr/bin/env python3
"""
Test Summary Display Functionality - Focus on data completeness and display-ready output
Tests that generated summaries contain all required fields for display systems.
"""

import pytest
import time
from unittest.mock import Mock, patch
from core.tools.logging.sinks.summary_sink import SummarySink


class TestSummaryDisplay:
    """Test SummarySink display functionality and data completeness"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.sink = SummarySink()
        self.captured_events = []
        
        # Mock logger to capture events
        self.mock_logger = Mock()
        self.mock_logger.emit = self.capture_event
        
        # Patch the logger in the summary sink
        with patch('core.tools.logging.core.manager.get_logger', return_value=self.mock_logger):
            self.sink = SummarySink()
    
    def teardown_method(self):
        """Clean up after each test"""
        self.captured_events.clear()
    
    def capture_event(self, event_type, **kwargs):
        """Capture emitted events for testing"""
        event_data = {"type": event_type, **kwargs}
        self.captured_events.append(event_data)
    
    def test_summary_is_display_ready(self):
        """Test that generated summary has all fields needed for display"""
        # Setup workflow with agent runs
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "test_workflow",
            "goal": "Test display functionality",
            "node_count": 3
        })
        
        # Add multiple agent runs
        agent_runs = [
            {
                "type": "agent_run",
                "agent_name": "researcher",
                "task": "Research topic",
                "success": True,
                "duration_ms": 2000,
                "tokens_prompt": 150,
                "tokens_completion": 75,
                "cost_estimate": 0.003,
                "model": "gpt-4"
            },
            {
                "type": "agent_run",
                "agent_name": "writer",
                "task": "Write content",
                "success": True,
                "duration_ms": 3000,
                "tokens_prompt": 200,
                "tokens_completion": 100,
                "cost_estimate": 0.004,
                "model": "gpt-4"
            }
        ]
        
        for run in agent_runs:
            self.sink.handle(run)
        
        # End workflow to generate summary
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "test_workflow",
            "success": True,
            "duration_ms": 5000
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify display-critical fields exist and are properly formatted
        summary = summary_event["summary"]
        display_fields = [
            "workflow_name", "goal", "duration_ms", "success",
            "total_agent_runs", "total_errors", "token_usage", "agent_run_summary"
        ]
        
        for field in display_fields:
            assert field in summary, f"Missing display field: {field}"
            assert summary[field] is not None, f"Display field is None: {field}"
        
        # Verify token usage is display-friendly
        token_usage = summary["token_usage"]
        assert isinstance(token_usage["total_tokens"], int)
        assert isinstance(token_usage["total_cost"], (int, float))
        assert token_usage["total_tokens"] >= 0
        assert token_usage["total_cost"] >= 0
    
    def test_summary_contains_all_required_sections(self):
        """Test that summary has complete structure for display"""
        # Setup and run workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "complete_workflow",
            "goal": "Test complete structure",
            "node_count": 2
        })
        
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "test_agent",
            "task": "Test task",
            "success": True,
            "duration_ms": 1000,
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.002,
            "model": "gpt-3.5-turbo"
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "complete_workflow",
            "success": True,
            "duration_ms": 1000
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Get the generated summary
        summary = summary_event["summary"]
        
        required_sections = [
            "workflow_name", "goal", "start_time", "duration_ms", "success",
            "node_count", "total_agent_runs", "successful_runs", "failed_runs",
            "total_errors", "token_usage", "agent_run_summary", "errors"
        ]
        
        for section in required_sections:
            assert section in summary, f"Missing required section: {section}"
    
    def test_summary_data_types_are_display_safe(self):
        """Test that all summary data is safe for display systems"""
        # Setup workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "safe_workflow",
            "goal": "Test data safety",
            "node_count": 1
        })
        
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "safe_agent",
            "task": "Safe task",
            "success": True,
            "duration_ms": 500,
            "tokens_prompt": 50,
            "tokens_completion": 25,
            "cost_estimate": 0.001,
            "model": "gpt-4"
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "safe_workflow",
            "success": True,
            "duration_ms": 500
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Get summary and verify no None values that could crash display
        summary = summary_event["summary"]
        
        def check_none_values(obj, path=""):
            if obj is None:
                assert False, f"Found None at {path}"
            elif isinstance(obj, dict):
                for key, value in obj.items():
                    check_none_values(value, f"{path}.{key}")
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    check_none_values(item, f"{path}[{i}]")
        
        check_none_values(summary)
    
    def test_summary_handles_empty_workflow(self):
        """Test summary generation for workflow with no agent runs"""
        # Start and immediately end workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "empty_workflow",
            "goal": "Test empty workflow",
            "node_count": 0
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "empty_workflow",
            "success": True,
            "duration_ms": 100
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify summary is still displayable
        summary = summary_event["summary"]
        assert summary["total_agent_runs"] == 0
        assert summary["total_tokens"] == 0
        assert summary["agent_run_summary"] == []  # Empty but valid array
        assert summary["successful_runs"] == 0
        assert summary["failed_runs"] == 0
        assert summary["total_errors"] == 0
    
    def test_summary_handles_failed_workflow(self):
        """Test summary generation for failed workflow"""
        # Setup workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "failed_workflow",
            "goal": "Test failure handling",
            "node_count": 2
        })
        
        # Add failed agent run
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "failing_agent",
            "task": "Failing task",
            "success": False,
            "duration_ms": 1000,
            "tokens_prompt": 100,
            "tokens_completion": 0,
            "cost_estimate": 0.002,
            "model": "gpt-4",
            "error": "Task failed"
        })
        
        # Add error
        self.sink.handle({
            "type": "error",
            "node_name": "failing_agent",
            "node_type": "agent",
            "error_message": "Agent failed to complete task"
        })
        
        # End workflow as failed
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "failed_workflow",
            "success": False,
            "duration_ms": 1000
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify failure data is properly captured for display
        summary = summary_event["summary"]
        assert summary["success"] is False
        assert summary["total_agent_runs"] == 1
        assert summary["failed_runs"] == 1
        assert summary["successful_runs"] == 0
        assert summary["total_errors"] == 1
        
        # Verify error details are display-ready
        assert len(summary["errors"]) == 1
        error = summary["errors"][0]
        assert "node_name" in error
        assert "error_message" in error
        assert "timestamp" in error
    
    def test_summary_token_usage_is_display_ready(self):
        """Test that token usage data is properly formatted for display"""
        # Setup workflow with multiple agents and models
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "token_test_workflow",
            "goal": "Test token display",
            "node_count": 3
        })
        
        # Add agent runs with different models
        agent_runs = [
            {
                "type": "agent_run",
                "agent_name": "researcher",
                "task": "Research",
                "success": True,
                "duration_ms": 2000,
                "tokens_prompt": 200,
                "tokens_completion": 100,
                "cost_estimate": 0.006,
                "model": "gpt-4"
            },
            {
                "type": "agent_run",
                "agent_name": "writer",
                "task": "Write",
                "success": True,
                "duration_ms": 1500,
                "tokens_prompt": 150,
                "tokens_completion": 75,
                "cost_estimate": 0.0045,
                "model": "gpt-3.5-turbo"
            }
        ]
        
        for run in agent_runs:
            self.sink.handle(run)
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "token_test_workflow",
            "success": True,
            "duration_ms": 3500
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify token usage structure is display-ready
        summary = summary_event["summary"]
        token_usage = summary["token_usage"]
        
        # Verify totals
        assert token_usage["total_tokens"] == 525  # 200+100+150+75
        assert token_usage["total_cost"] == 0.0105  # 0.006+0.0045
        
        # Verify grouping by agent
        assert "researcher" in token_usage["by_agent"]
        assert "writer" in token_usage["by_agent"]
        assert token_usage["by_agent"]["researcher"]["tokens"] == 300
        assert token_usage["by_agent"]["writer"]["tokens"] == 225
        
        # Verify grouping by model
        assert "gpt-4" in token_usage["by_model"]
        assert "gpt-3.5-turbo" in token_usage["by_model"]
        assert token_usage["by_model"]["gpt-4"]["tokens"] == 300
        assert token_usage["by_model"]["gpt-3.5-turbo"]["tokens"] == 225
    
    def test_summary_agent_run_summary_is_display_ready(self):
        """Test that agent run summary contains all display fields"""
        # Setup workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "agent_display_test",
            "goal": "Test agent display",
            "node_count": 2
        })
        
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "display_test_agent",
            "task": "Test display fields",
            "success": True,
            "duration_ms": 2500,
            "tokens_prompt": 125,
            "tokens_completion": 62,
            "cost_estimate": 0.00375,
            "model": "gpt-4"
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "agent_display_test",
            "success": True,
            "duration_ms": 2500
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify agent run summary structure
        summary = summary_event["summary"]
        agent_summary = summary["agent_run_summary"][0]
        
        # Verify all required display fields
        display_fields = [
            "agent_name", "task", "success", "duration_ms", 
            "tokens", "cost", "model"
        ]
        
        for field in display_fields:
            assert field in agent_summary, f"Missing agent display field: {field}"
            assert agent_summary[field] is not None, f"Agent field is None: {field}"
        
        # Verify calculated fields
        assert agent_summary["tokens"] == 187  # 125 + 62
        assert agent_summary["cost"] == 0.00375
        assert agent_summary["agent_name"] == "display_test_agent"
        assert agent_summary["model"] == "gpt-4"
    
    def test_summary_handles_missing_optional_fields(self):
        """Test that summary handles missing optional fields gracefully"""
        # Setup workflow with minimal data
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "minimal_workflow",
            "goal": "Test minimal data"
        })
        
        # Add agent run with minimal data
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "minimal_agent",
            "task": "Minimal task"
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "minimal_workflow",
            "success": True
        })
        
        # Verify event emission
        assert len(self.captured_events) == 1
        summary_event = self.captured_events[0]
        assert summary_event["type"] == "workflow_summary"
        
        # Verify summary is still displayable with defaults
        summary = summary_event["summary"]
        
        # Check that required fields have sensible defaults
        assert summary["workflow_name"] == "minimal_workflow"
        assert summary["goal"] == "Test minimal data"
        assert summary["success"] is True
        assert summary["total_agent_runs"] == 1
        assert summary["total_tokens"] == 0  # Default for missing tokens
        assert summary["total_cost"] == 0.0  # Default for missing cost
        assert summary["duration_ms"] == 0  # Default for missing duration
    
    def test_summary_event_emission_structure(self):
        """Test that workflow_summary event has proper structure for display systems"""
        # Setup and run workflow
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "event_test_workflow",
            "goal": "Test event structure",
            "node_count": 1
        })
        
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "event_test_agent",
            "task": "Test event",
            "success": True,
            "duration_ms": 1000,
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.003,
            "model": "gpt-4"
        })
        
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "event_test_workflow",
            "success": True,
            "duration_ms": 1000
        })
        
        # Verify event structure
        assert len(self.captured_events) == 1
        event = self.captured_events[0]
        
        # Verify event type and required fields
        assert event["type"] == "workflow_summary"
        assert "workflow_name" in event
        assert "summary" in event
        
        # Verify summary is a complete dictionary
        summary = event["summary"]
        assert isinstance(summary, dict)
        assert len(summary) > 0
        
        # Verify event can be consumed by display systems
        assert event["workflow_name"] == "event_test_workflow"
        assert summary["workflow_name"] == "event_test_workflow"

    def test_debug_field_names_in_events(self):
        """Debug test to see exactly what field names are being used in events"""
        # Setup workflow with agent runs
        self.sink.handle({
            "type": "workflow_start",
            "workflow_name": "debug_workflow",
            "goal": "Debug field names",
            "node_count": 2
        })
        
        # Add agent run
        self.sink.handle({
            "type": "agent_run",
            "agent_name": "debug_agent",
            "task": "Debug task",
            "success": True,
            "duration_ms": 1000,
            "tokens_prompt": 50,
            "tokens_completion": 25,
            "cost_estimate": 0.001,
            "model": "gpt-4"
        })
        
        # End workflow to generate summary
        self.sink.handle({
            "type": "workflow_end",
            "workflow_name": "debug_workflow",
            "success": True,
            "duration_ms": 2000
        })
        
        # Debug: Print all captured events with their field structure
        print(f"\n🔍 DEBUG: Captured {len(self.captured_events)} events:")
        for i, event in enumerate(self.captured_events):
            print(f"  Event {i+1}:")
            print(f"    Raw event: {event}")
            print(f"    Has 'kind': {'kind' in event}")
            print(f"    Has 'type': {'type' in event}")
            if 'kind' in event:
                print(f"    kind value: {event['kind']}")
            if 'type' in event:
                print(f"    type value: {event['type']}")
            print()
        
        # Look specifically for workflow_summary event
        summary_events = [e for e in self.captured_events if e.get("kind") == "workflow_summary" or e.get("type") == "workflow_summary"]
        print(f"📊 Found {len(summary_events)} workflow_summary events:")
        for i, event in enumerate(summary_events):
            print(f"  Summary {i+1}:")
            print(f"    Raw event: {event}")
            print(f"    Field names present: {list(event.keys())}")
            print(f"    Event identifier: kind={event.get('kind')}, type={event.get('type')}")
            print()
        
        # Test both field access patterns
        kinds_only = [e.get("kind") for e in self.captured_events]
        types_only = [e.get("type") for e in self.captured_events]
        dual_check = [e.get("kind") or e.get("type") for e in self.captured_events]
        
        print(f"🔍 Field access results:")
        print(f"  kinds_only: {kinds_only}")
        print(f"  types_only: {types_only}")
        print(f"  dual_check: {dual_check}")
        print(f"  workflow_summary count by method:")
        print(f"    kinds_only: {kinds_only.count('workflow_summary')}")
        print(f"    types_only: {types_only.count('workflow_summary')}")
        print(f"    dual_check: {dual_check.count('workflow_summary')}")
        
        # Assertions to help identify the issue
        assert len(summary_events) == 1, f"Expected 1 workflow_summary, got {len(summary_events)}"
        
        summary_event = summary_events[0]
        print(f"✅ Summary event found with fields: {list(summary_event.keys())}")
        
        # This will help us see exactly what's happening
        if "kind" in summary_event and "type" in summary_event:
            print(f"⚠️  WARNING: Event has BOTH 'kind' and 'type' fields!")
            print(f"    kind: {summary_event['kind']}")
            print(f"    type: {summary_event['type']}")
        elif "kind" in summary_event:
            print(f"✅ Event uses 'kind' field: {summary_event['kind']}")
        elif "type" in summary_event:
            print(f"✅ Event uses 'type' field: {summary_event['type']}")
        else:
            print(f"❌ Event has neither 'kind' nor 'type' field!")
            print(f"    Available fields: {list(summary_event.keys())}")
