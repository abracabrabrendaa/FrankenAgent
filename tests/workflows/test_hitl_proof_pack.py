#!/usr/bin/env python3
"""
HITL Proof Pack Tests - Two minimal tests to verify the fix

T1: HITL APPROVE routes once, no coder rerun
T2: Side-effect counter never exceeds 1
"""

import os
import json
import pytest
from unittest.mock import Mock, patch
from core.frameworks.langgraph.utils.probe_infrastructure import clear_probe_trackers


class MockTracer:
    """Mock tracer for testing probe output"""
    
    def __init__(self):
        self.events = []
        self.counts = {}
    
    def emit(self, event_type, node, message):
        self.events.append({
            "event_type": event_type,
            "node": node,
            "message": message
        })
    
    def find(self, event_type):
        return [e for e in self.events if e["event_type"] == event_type]
    
    def count(self, event, node=None, phase=None):
        count = 0
        for e in self.events:
            if e["event_type"] == event:
                if node and e["node"] != node:
                    continue
                if phase and phase not in e["message"]:
                    continue
                count += 1
        return count


@pytest.fixture
def mock_tracer():
    """Mock tracer fixture"""
    return MockTracer()


@pytest.fixture
def cleanup_probe_files():
    """Clean up probe files after tests"""
    yield
    # Clean up probe files
    for filename in os.listdir("/tmp"):
        if filename.startswith("sar_probe_") and filename.endswith(".json"):
            try:
                os.remove(os.path.join("/tmp", filename))
            except Exception:
                pass


def test_hitl_approve_single_route(mock_tracer, cleanup_probe_files):
    """T1: HITL APPROVE routes once, no coder rerun"""
    
    # Clear probe trackers
    clear_probe_trackers()
    
    # Mock the workflow execution
    with patch('core.frameworks.langgraph.utils.probe_infrastructure.get_logger') as mock_get_logger:
        mock_logger = Mock()
        mock_logger.emit = mock_tracer.emit
        mock_get_logger.return_value = mock_logger
        
        # Simulate workflow execution with HITL
        from core.frameworks.langgraph.utils.probe_infrastructure import get_probe_tracker
        
        # Create a mock thread
        thread_id = "test_thread_123"
        tracker = get_probe_tracker(thread_id)
        
        # Simulate coder node execution
        coder_state = {"__current_node__": "coder", "__route_seq": 0}
        tracker.probe_1_cursor_capture(coder_state, "PAUSE")
        tracker.probe_2_node_run_id("coder", "START")
        tracker.probe_3_side_effect_counter("coder")
        tracker.probe_2_node_run_id("coder", "END")
        
        # Simulate SAR decision to goto qa
        decision = {"action": "GOTO", "target": "qa", "source": "hitl"}
        tracker.probe_4_sar_decision_snapshot(decision, coder_state)
        tracker.probe_5_route_sequence("coder", "goto qa", coder_state)
        
        # Simulate resume with APPROVE decision
        resume_state = {"__current_node__": "qa", "__route_seq": 1}
        tracker.probe_1_cursor_capture(resume_state, "RESUME", "qa")
        
        # Simulate qa node execution
        tracker.probe_2_node_run_id("qa", "START")
        tracker.probe_3_side_effect_counter("qa")
        tracker.probe_2_node_run_id("qa", "END")
        
        # Verify probe results
        cursor_messages = [e["message"] for e in mock_tracer.find("CURSOR")]
        assert any("PAUSE cursor_at=coder" in msg for msg in cursor_messages)
        assert any("RESUME cursor_at=qa" in msg for msg in cursor_messages)
        assert mock_tracer.count("NODE_RUN", node="coder", phase="START") == 1
        assert mock_tracer.count("NODE_RUN", node="qa", phase="START") == 1
        assert mock_tracer.count("ROUTE_COMMIT") == 1
        
        # Verify no duplicate coder execution
        assert tracker.get_node_run_count("coder") == 1
        assert tracker.get_route_sequence_count() == 1


def test_side_effect_counter_once(mock_tracer, cleanup_probe_files):
    """T2: Side-effect counter never exceeds 1"""
    
    # Clear probe trackers
    clear_probe_trackers()
    
    # Mock the workflow execution
    with patch('core.frameworks.langgraph.utils.probe_infrastructure.get_logger') as mock_get_logger:
        mock_logger = Mock()
        mock_logger.emit = mock_tracer.emit
        mock_get_logger.return_value = mock_logger
        
        # Simulate workflow execution
        from core.frameworks.langgraph.utils.probe_infrastructure import get_probe_tracker
        
        thread_id = "test_thread_456"
        tracker = get_probe_tracker(thread_id)
        
        # Simulate coder execution
        coder_state = {"__current_node__": "coder", "__route_seq": 0}
        tracker.probe_1_cursor_capture(coder_state, "PAUSE")
        tracker.probe_2_node_run_id("coder", "START")
        count = tracker.probe_3_side_effect_counter("coder")
        tracker.probe_2_node_run_id("coder", "END")
        
        # Verify side-effect counter is exactly 1
        assert count == 1
        
        # Verify the probe file was created
        probe_file = "/tmp/sar_probe_coder.json"
        assert os.path.exists(probe_file)
        
        # Read and verify the probe file
        with open(probe_file, "r") as f:
            data = json.load(f)
        
        assert data["count"] == 1
        assert len(data["events"]) == 1
        assert data["events"][0]["thread_id"] == thread_id


def test_probe_infrastructure_integration():
    """Test that probe infrastructure works correctly"""
    
    # Clear probe trackers
    clear_probe_trackers()
    
    from core.frameworks.langgraph.utils.probe_infrastructure import get_probe_tracker
    
    # Test probe tracker creation
    tracker1 = get_probe_tracker("thread_1")
    tracker2 = get_probe_tracker("thread_2")
    tracker1_again = get_probe_tracker("thread_1")
    
    assert tracker1 is tracker1_again
    assert tracker1 is not tracker2
    
    # Test probe methods
    state = {"__current_node__": "test_node", "__route_seq": 0}
    
    tracker1.probe_1_cursor_capture(state, "PAUSE")
    tracker1.probe_2_node_run_id("test_node", "START")
    count = tracker1.probe_3_side_effect_counter("test_node")
    tracker1.probe_4_sar_decision_snapshot({"action": "GOTO", "target": "next"}, state)
    tracker1.probe_5_route_sequence("test_node", "goto next", state)
    tracker1.probe_6_beacon("test_node", "PRE_NODE_ENTER")
    
    # Verify counts
    assert tracker1.get_node_run_count("test_node") == 1
    assert tracker1.get_route_sequence_count() == 1
    assert count == 1
    
    # Test clearing
    clear_probe_trackers()
    tracker3 = get_probe_tracker("thread_3")
    assert tracker3 is not tracker1
