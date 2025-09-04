#!/usr/bin/env python3
"""
Pipeline tests for SummarySink:
- Autogen per-agent aggregation
- LangGraph per-agent aggregation
- Streaming deltas ignored; final counted
- Session ID discipline (no cross-contamination)
"""

import time
from typing import Any, Dict, List
import pytest
from unittest.mock import patch

from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.core.manager import get_logger
from dotenv import load_dotenv
load_dotenv()

# ------- helper capture --------

class Capture:
    def __init__(self):
        self.events: List[Dict[str, Any]] = []

    def emit(self, event_type: str, **payload):
        self.events.append({"type": event_type, "payload": payload, "ts": time.time()})

    def summaries(self):
        return [e for e in self.events if e["type"] == "workflow_summary"]

    def last_summary(self):
        s = self.summaries()
        return s[-1]["payload"] if s else None


# ------- fixtures --------

@pytest.fixture
def logger_with_summary_only(monkeypatch):
    """
    Returns a fresh logger with ONLY the SummarySink registered.
    Avoids EnvProbe/Display and duplicate sinks.
    """
    logger = get_logger()
    # wipe existing sinks if your framework allows; otherwise register on a new manager
    logger.sink_manager.sinks = []
    sink = SummarySink()
    logger.sink_manager.register_sink(sink)
    return logger


@pytest.fixture
def cap_emit():
    cap = Capture()
    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap.emit):
        yield cap


# ------- tests --------

def test_autogen_per_agent_aggregation(logger_with_summary_only, cap_emit):
    lg = logger_with_summary_only

    # Start Autogen session
    lg.emit("collaboration_start", session_id="S-A1", framework="autogen")

    # Agent step (turn alias handled by sink if using 'turn', not 'turn_number')
    lg.emit("agent_selected", session_id="S-A1", agent_name="agent_1", turn_number=1)

    # Streaming deltas (should be ignored) - use 'status' instead of 'streaming_final'
    lg.emit("llm_response", session_id="S-A1", agent_name="agent_1",
            model="gpt-4", tokens_prompt=5, tokens_completion=2,
            status="streaming")
    lg.emit("llm_response", session_id="S-A1", agent_name="agent_1",
            model="gpt-4", tokens_prompt=7, tokens_completion=3,
            status="streaming")

    # Final LLM usage (count this one only)
    lg.emit("llm_response", session_id="S-A1", agent_name="agent_1",
            model="gpt-4", tokens_prompt=100, tokens_completion=40,
            cost_estimate=0.001, status="success")

    # End
    lg.emit("collaboration_completion", session_id="S-A1", final_turn=1)

    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None, "No workflow_summary emitted for Autogen"

    assert s["framework"] == "autogen"
    assert s["tokens"]["prompt"] == 100
    assert s["tokens"]["completion"] == 40
    assert s["tokens"]["total"] == 140
    assert s["llm_calls"] == 1
    assert s["cost_estimate"] == 0.001

    # per-agent block present and correct
    by_agent = {a["agent"]: a for a in s["agents"]}
    a1 = by_agent["agent_1"]
    assert a1["llm_calls"] == 1
    assert a1["tokens"]["prompt"] == 100
    assert a1["models"] == ["gpt-4"]


def test_langgraph_per_agent_aggregation(logger_with_summary_only, cap_emit):
    lg = logger_with_summary_only

    # Start LangGraph session
    lg.emit("workflow_start", workflow_id="S-L1", workflow_name="test_workflow", framework="langgraph")

    # Optional node events (unique nodes counted if rules expose nodes)
    lg.emit("node_start", workflow_id="S-L1", node_name="Fetch")
    lg.emit("node_end", workflow_id="S-L1", node_name="Fetch", success=True)
    lg.emit("node_start", workflow_id="S-L1", node_name="Summarize")
    lg.emit("node_end", workflow_id="S-L1", node_name="Summarize", success=True)

    # LLM usage (final) - use workflow_id for LangGraph events
    lg.emit("llm_response", workflow_id="S-L1", agent_name="planner",
            model="gpt-4o", tokens_prompt=60, tokens_completion=20,
            cost_estimate=0.002, status="success")

    lg.emit("workflow_end", workflow_id="S-L1", workflow_name="test_workflow", success=True)

    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None, "No workflow_summary emitted for LangGraph"

    assert s["framework"] == "langgraph"
    assert s["tokens"]["prompt"] == 60
    assert s["tokens"]["completion"] == 20
    assert s["tokens"]["total"] == 80
    assert s["llm_calls"] == 1
    assert s["cost_estimate"] == 0.002

    by_agent = {a["agent"]: a for a in s["agents"]}
    planner = by_agent["planner"]
    assert planner["llm_calls"] == 1
    assert planner["models"] == ["gpt-4o"]


def test_streaming_deltas_ignored(logger_with_summary_only, cap_emit):
    lg = logger_with_summary_only

    lg.emit("workflow_start", workflow_id="S-L2", workflow_name="test_workflow", framework="langgraph")
    lg.emit("llm_response", workflow_id="S-L2", agent_name="runner",
            model="test", tokens_prompt=1, tokens_completion=1, status="streaming")
    lg.emit("llm_response", workflow_id="S-L2", agent_name="runner",
            model="test", tokens_prompt=2, tokens_completion=2, status="streaming")
    lg.emit("llm_response", workflow_id="S-L2", agent_name="runner",
            model="test", tokens_prompt=10, tokens_completion=5, status="success")
    lg.emit("workflow_end", workflow_id="S-L2", workflow_name="test_workflow", success=True)

    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s["tokens"]["total"] == 15
    assert s["llm_calls"] == 1


def test_session_id_discipline(logger_with_summary_only, cap_emit):
    lg = logger_with_summary_only

    # Two sessions interleaved
    lg.emit("collaboration_start", session_id="S-A2", framework="autogen")
    lg.emit("workflow_start", workflow_id="S-L3", workflow_name="test_workflow", framework="langgraph")

    lg.emit("llm_response", session_id="S-A2", agent_name="a",
            model="x", tokens_prompt=10, tokens_completion=1, status="success")
    lg.emit("llm_response", workflow_id="S-L3", agent_name="b",
            model="y", tokens_prompt=7, tokens_completion=3, status="success")

    lg.emit("collaboration_completion", session_id="S-A2", final_turn=1)
    lg.emit("workflow_end", workflow_id="S-L3", workflow_name="test_workflow", success=True)

    time.sleep(0.05)
    summaries = cap_emit.summaries()
    # last two should correspond to S-A2 and S-L3; verify isolation
    by_sid = {e["payload"]["session_id"]: e["payload"] for e in summaries[-2:]}
    assert by_sid["S-A2"]["tokens"]["total"] == 11
    assert by_sid["S-L3"]["tokens"]["total"] == 10


def test_summary_sink_directly():
    """
    Test SummarySink directly without going through the logging pipeline.
    This isolates whether the issue is with the sink or with schema validation upstream.
    """
    from unittest.mock import patch
    
    # Create sink directly
    sink = SummarySink()
    
    # Mock the emit function to capture summaries
    summaries = []
    def mock_emit(event_type, **payload):
        if event_type == "workflow_summary":
            summaries.append(payload)
    
    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=mock_emit):
        # Test Autogen session directly
        sink.handle({
            "kind": "collaboration_start",
            "session_id": "S-DIRECT",
            "framework": "autogen",
            "ts": time.time()
        })
        
        # Add agent step
        sink.handle({
            "kind": "agent_selected", 
            "session_id": "S-DIRECT",
            "agent_name": "test_agent",
            "turn_number": 1,
            "ts": time.time()
        })
        
        # Add streaming delta (should be ignored)
        sink.handle({
            "kind": "llm_response",
            "session_id": "S-DIRECT", 
            "agent_name": "test_agent",
            "model": "gpt-4",
            "status": "streaming",
            "tokens_prompt": 5,
            "tokens_completion": 2,
            "ts": time.time()
        })
        
        # Add final response (should be counted)
        sink.handle({
            "kind": "llm_response",
            "session_id": "S-DIRECT",
            "agent_name": "test_agent", 
            "model": "gpt-4",
            "status": "success",
            "tokens_prompt": 100,
            "tokens_completion": 40,
            "cost_estimate": 0.001,
            "ts": time.time()
        })
        
        # End session
        sink.handle({
            "kind": "collaboration_completion",
            "session_id": "S-DIRECT",
            "final_turn": 1,
            "ts": time.time()
        })
        
        # Check that summary was emitted
        assert len(summaries) == 1, f"Expected 1 summary, got {len(summaries)}"
        
        summary = summaries[0]
        assert summary["session_id"] == "S-DIRECT"
        assert summary["framework"] == "autogen"
        assert summary["tokens"]["prompt"] == 100
        assert summary["tokens"]["completion"] == 40
        assert summary["tokens"]["total"] == 140
        assert summary["llm_calls"] == 1
        assert summary["cost_estimate"] == 0.001
        
        # Check per-agent data
        assert len(summary["agents"]) == 1
        agent_data = summary["agents"][0]
        assert agent_data["agent"] == "test_agent"
        assert agent_data["llm_calls"] == 1
        assert agent_data["tokens"]["prompt"] == 100
        assert agent_data["models"] == ["gpt-4"]
        
        print("✅ SummarySink direct test passed - the sink itself is working correctly!")
        print(f"   Summary: {summary}")


def test_schema_validation_failure_visibility(logger_with_summary_only, capsys):
    """
    Test that schema validation failures are properly visible in output.
    This captures the unique diagnostic testing pattern from the diagnostics folder.
    """
    lg = logger_with_summary_only
    
    # Start valid session
    lg.emit("collaboration_start", session_id="S-VALID", framework="autogen")
    
    # Emit invalid LLM event (missing required 'status' field)
    # This should be rejected by schema validation
    lg.emit("llm_response", session_id="S-VALID", agent_name="test", 
            model="gpt-4", tokens_prompt=10, tokens_completion=5)
    
    # End session
    lg.emit("collaboration_completion", session_id="S-VALID", final_turn=1)
    
    time.sleep(0.05)
    
    # Capture stdout/stderr to verify validation error was visible
    captured = capsys.readouterr()
    output = captured.out + captured.err
    
    # Verify schema validation error was visible
    assert "Schema validation failed for llm_response" in output, \
        "Schema validation failure should be visible in output"
    
    # Verify the invalid event didn't reach the summary sink
    # (This tests the rejection behavior)
    # Note: We can't easily test this without modifying the test setup,
    # but the main point is that validation errors are visible
