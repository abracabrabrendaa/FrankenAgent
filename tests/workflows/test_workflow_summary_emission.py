#!/usr/bin/env python3
"""
Test that workflow_summary events can be emitted and received with the updated model
"""

import time
from typing import List, Dict, Any
from unittest.mock import patch

from core.tools.logging.core.manager import get_logger
from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.utils.framework_rules import framework_rules
from dotenv import load_dotenv
load_dotenv()

class TestEventCapture:
    """Capture emitted events for testing"""
    def __init__(self):
        self.events: List[Dict[str, Any]] = []
    
    def emit(self, event_type: str, **payload):
        """Capture emitted events"""
        self.events.append({
            "type": event_type,
            "payload": payload,
            "timestamp": time.time()
        })
    
    def get_events_by_type(self, event_type: str) -> List[Dict[str, Any]]:
        """Get all events of a specific type"""
        return [e for e in self.events if e["type"] == event_type]
    
    def get_latest_event(self, event_type: str) -> Dict[str, Any]:
        """Get the most recent event of a specific type"""
        events = self.get_events_by_type(event_type)
        return events[-1] if events else {}

def test_framework_detection():
    """Test that the framework rules utility correctly detects frameworks"""
    print("🧪 Testing framework detection...")
    
    # Test autogen detection
    autogen_event = {"framework": "autogen", "kind": "collaboration_start"}
    framework = framework_rules.detect_framework(autogen_event)
    assert framework == "autogen", f"Expected 'autogen', got '{framework}'"
    
    # Test langgraph detection
    langgraph_event = {"framework": "langgraph", "kind": "workflow_start"}
    framework = framework_rules.detect_framework(langgraph_event)
    assert framework == "langgraph", f"Expected 'langgraph', got '{framework}'"
    
    # Test default detection
    default_event = {"kind": "unknown_event"}
    framework = framework_rules.detect_framework(default_event)
    assert framework == "default", f"Expected 'default', got '{framework}'"
    
    print("✅ Framework detection working correctly")

def test_framework_rules_loading():
    """Test that framework rules are loaded correctly"""
    print("🧪 Testing framework rules loading...")
    
    # Test autogen rules loading
    autogen_rules = framework_rules.load_rules("autogen")
    assert "start_events" in autogen_rules, "Autogen rules should have start_events"
    assert "collaboration_start" in autogen_rules["start_events"], "Autogen should start with collaboration_start"
    assert "sum_fields" in autogen_rules, "Autogen rules should have sum_fields"
    
    # Test langgraph rules loading
    langgraph_rules = framework_rules.load_rules("langgraph")
    assert "start_events" in langgraph_rules, "LangGraph rules should have start_events"
    assert "workflow_start" in langgraph_rules["start_events"], "LangGraph should start with workflow_start"
    assert "node" in langgraph_rules, "LangGraph rules should have node config"
    
    # Test default rules fallback
    default_rules = framework_rules.load_rules("unknown_framework")
    assert "start_events" in default_rules, "Default rules should have start_events"
    
    print("✅ Framework rules loading working correctly")

def test_session_id_extraction():
    """Test that session IDs are extracted correctly"""
    print("🧪 Testing session ID extraction...")
    
    # Test autogen session ID extraction
    autogen_event = {
        "framework": "autogen",
        "kind": "collaboration_start",
        "session_id": "test_session_123"
    }
    session_id = framework_rules.get_session_id(autogen_event)
    assert session_id == "test_session_123", f"Expected 'test_session_123', got '{session_id}'"
    
    # Test langgraph session ID extraction
    langgraph_event = {
        "framework": "langgraph",
        "kind": "workflow_start",
        "workflow_id": "test_workflow_456"
    }
    session_id = framework_rules.get_session_id(langgraph_event)
    assert session_id == "test_workflow_456", f"Expected 'test_workflow_456', got '{session_id}'"
    
    # Test fallback session ID extraction
    fallback_event = {
        "kind": "unknown_event",
        "session_id": "fallback_session"
    }
    session_id = framework_rules.get_session_id(fallback_event)
    assert session_id == "fallback_session", f"Expected 'fallback_session', got '{session_id}'"
    
    print("✅ Session ID extraction working correctly")

def test_workflow_boundary_detection():
    """Test that workflow boundary events are correctly identified"""
    print("🧪 Testing workflow boundary detection...")
    
    # Test workflow start events
    workflow_start = {"kind": "workflow_start", "workflow_id": "test"}
    assert framework_rules.is_workflow_boundary_event(workflow_start), "workflow_start should be a boundary event"
    
    # Test workflow end events
    workflow_end = {"kind": "workflow_end", "workflow_id": "test"}
    assert framework_rules.is_workflow_boundary_event(workflow_end), "workflow_end should be a boundary event"
    
    # Test collaboration start events
    collab_start = {"kind": "collaboration_start", "session_id": "test"}
    assert framework_rules.is_workflow_boundary_event(collab_start), "collaboration_start should be a boundary event"
    
    # Test collaboration completion events
    collab_end = {"kind": "collaboration_completion", "session_id": "test"}
    assert framework_rules.is_workflow_boundary_event(collab_end), "collaboration_completion should be a boundary event"
    
    # Test non-boundary events
    node_start = {"kind": "node_start", "node_name": "test"}
    assert not framework_rules.is_workflow_boundary_event(node_start), "node_start should NOT be a boundary event"
    
    span_start = {"kind": "span_start", "span_name": "test"}
    assert not framework_rules.is_workflow_boundary_event(span_start), "span_start should NOT be a boundary event"
    
    print("✅ Workflow boundary detection working correctly")

def test_workflow_summary_emission():
    """Test that the SummarySink can emit workflow_summary events"""
    print("🧪 Testing workflow_summary event emission...")
    
    # Create event capture
    event_capture = TestEventCapture()
    
    # Mock the emit function to capture events
    with patch('core.tools.logging.sinks.summary_sink.emit', side_effect=event_capture.emit):
        # Create a logger and register the SummarySink
        logger = get_logger()
        summary_sink = SummarySink()
        logger.sink_manager.register_sink(summary_sink)
        
        # Test LangGraph workflow
        print("  📋 Testing LangGraph workflow...")
        
        logger.emit("workflow_start", 
                    workflow_id="test_workflow_001",
                    framework="langgraph",
                    workflow_name="test_workflow")
        
        logger.emit("llm_response",
                    workflow_id="test_workflow_001",
                    agent_name="test_agent",
                    status="success",
                    model="gpt-4",
                    tokens_prompt=100,
                    tokens_completion=50,
                    cost_estimate=0.002)
        
        logger.emit("workflow_end",
                    workflow_id="test_workflow_001",
                    workflow_name="test_workflow",
                    success=True)
        
        # Wait for processing
        time.sleep(0.1)
        
        # Verify LangGraph summary was emitted
        langgraph_summaries = event_capture.get_events_by_type("workflow_summary")
        assert len(langgraph_summaries) >= 1, "Should have at least one LangGraph summary"
        
        langgraph_summary = langgraph_summaries[-1]["payload"]
        assert langgraph_summary["session_id"] == "test_workflow_001", "Session ID should match"
        assert langgraph_summary["framework"] == "langgraph", "Framework should be langgraph"
        assert "tokens" in langgraph_summary, "Should have tokens section"
        assert langgraph_summary["tokens"]["prompt"] == 100, "Prompt tokens should match"
        assert langgraph_summary["tokens"]["completion"] == 50, "Completion tokens should match"
        assert langgraph_summary["tokens"]["total"] == 150, "Total tokens should be calculated"
        assert langgraph_summary["cost_estimate"] == 0.002, "Cost should match"
        
        print("  ✅ LangGraph workflow summary emitted correctly")
        
        # Test AutoGen collaboration
        print("  📋 Testing AutoGen collaboration...")
        
        logger.emit("collaboration_start",
                    session_id="test_collab_001",
                    framework="autogen",
                    pattern_type="round_robin")
        
        logger.emit("agent_selected",
                    session_id="test_collab_001",
                    agent_name="agent_1",
                    turn_number=1)
        
        logger.emit("llm_response",
                    session_id="test_collab_001",
                    agent_name="agent_1",
                    status="success",
                    model="gpt-4",
                    tokens_prompt=75,
                    tokens_completion=25,
                    cost_estimate=0.001)
        
        logger.emit("collaboration_completion",
                    session_id="test_collab_001",
                    final_turn=1)
        
        # Wait for processing
        time.sleep(0.1)
        
        # Verify AutoGen summary was emitted
        autogen_summaries = event_capture.get_events_by_type("workflow_summary")
        assert len(autogen_summaries) >= 2, "Should have at least two summaries (LangGraph + AutoGen)"
        
        autogen_summary = autogen_summaries[-1]["payload"]
        assert autogen_summary["session_id"] == "test_collab_001", "Session ID should match"
        assert autogen_summary["framework"] == "autogen", "Framework should be autogen"
        assert "tokens" in autogen_summary, "Should have tokens section"
        assert autogen_summary["tokens"]["prompt"] == 75, "Prompt tokens should match"
        assert autogen_summary["tokens"]["completion"] == 25, "Completion tokens should match"
        assert autogen_summary["tokens"]["total"] == 100, "Total tokens should be calculated"
        assert autogen_summary["cost_estimate"] == 0.001, "Cost should match"
        
        print("  ✅ AutoGen collaboration summary emitted correctly")
        
        # Test interleaved sessions
        print("  📋 Testing interleaved sessions...")
        
        # Start second LangGraph workflow
        logger.emit("workflow_start", 
                    workflow_id="test_workflow_002",
                    framework="langgraph",
                    workflow_name="test_workflow_2")
        
        # Add some events to first AutoGen session
        logger.emit("llm_response",
                    session_id="test_collab_001",
                    workflow_id="test_workflow_002",
                    agent_name="agent_2",
                    status="success",
                    model="gpt-4",
                    tokens_prompt=50,
                    tokens_completion=25,
                    cost_estimate=0.0005)
        
        # Complete second LangGraph workflow
        logger.emit("workflow_end",
                    workflow_id="test_workflow_002",
                    workflow_name="test_workflow_2",
                    success=True)
        
        # Wait for processing
        time.sleep(0.1)
        
        # Verify we have three summaries total
        all_summaries = event_capture.get_events_by_type("workflow_summary")
        assert len(all_summaries) >= 3, f"Should have at least 3 summaries, got {len(all_summaries)}"
        
        print("  ✅ Interleaved sessions handled correctly")
        
        print("✅ All workflow_summary event emission tests passed!")

def test_error_handling():
    """Test error handling in the SummarySink"""
    print("🧪 Testing error handling...")
    
    sink = SummarySink()
    
    # Test with invalid event (no kind)
    try:
        sink.handle({})
        print("  ✅ Handled event without kind gracefully")
    except Exception as e:
        print(f"  ❌ Failed to handle event without kind: {e}")
        raise
    
    # Test with event that has no session ID
    try:
        sink.handle({"kind": "unknown_event", "data": "test"})
        print("  ✅ Handled event without session ID gracefully")
    except Exception as e:
        print(f"  ❌ Failed to handle event without session ID: {e}")
        raise
    
    # Test with malformed numeric data
    try:
        sink.handle({
            "kind": "llm_response",
            "session_id": "test_error_session",
            "tokens_prompt": "invalid_number",
            "cost_estimate": "not_a_number"
        })
        print("  ✅ Handled malformed numeric data gracefully")
    except Exception as e:
        print(f"  ❌ Failed to handle malformed numeric data: {e}")
        raise
    
    print("✅ Error handling working correctly")

def run_all_tests():
    """Run all tests with proper error handling"""
    print("🚀 Starting comprehensive SummarySink tests...\n")
    
    tests = [
        test_framework_detection,
        test_framework_rules_loading,
        test_session_id_extraction,
        test_workflow_boundary_detection,
        test_workflow_summary_emission,
        test_error_handling
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
            print(f"✅ {test.__name__} passed\n")
        except Exception as e:
            failed += 1
            print(f"❌ {test.__name__} failed: {e}\n")
            import traceback
            traceback.print_exc()
    
    print(f"📊 Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed!")
        return True
    else:
        print("💥 Some tests failed!")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
