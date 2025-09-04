#!/usr/bin/env python3
"""
Summary pipeline diagnostics:

L0: Direct sink unit test (no logger/schema) — proves sink logic on its own.
L1: Pipeline with schema/manager — shows which events are rejected/modified and why.
L2: End-to-end minimal workflow — verifies summarizer input & emitted summary.

These tests **do not modify prod code**; they instrument via local taps and monkeypatching.
"""

import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch

import pytest

# Import the real sink + logger
from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.manager import get_logger
from core.tools.logging.base import BaseSink

# ----------------------------
# Shared helpers (local taps)
# ----------------------------

@dataclass
class TraceEvent:
    stage: str              # e.g., 'raw_emit', 'validated', 'sink_input', 'summary_emit', 'validation_error'
    kind: str               # event kind e.g., 'llm_response'
    payload: Dict[str, Any] # event body as seen at this stage
    ts: float

class TraceBuffer:
    def __init__(self):
        self.trace: List[TraceEvent] = []

    def push(self, stage: str, kind: str, payload: Dict[str, Any]):
        # copy payload shallowly to freeze visibility at time of tap
        self.trace.append(TraceEvent(stage, kind, dict(payload), time.time()))

    def of_stage(self, stage: str) -> List[TraceEvent]:
        return [t for t in self.trace if t.stage == stage]

    def last_of_stage(self, stage: str) -> Optional[TraceEvent]:
        items = self.of_stage(stage)
        return items[-1] if items else None

    def kinds_by_stage(self, stage: str) -> List[str]:
        return [t.kind for t in self.of_stage(stage)]

# A "wiretap sink" that just records what the sink manager hands to sinks.
class WiretapSink(BaseSink):
    def __init__(self, tb: TraceBuffer):
        super().__init__()
        self.tb = tb
    def handle(self, event: Dict[str, Any]):
        kind = event.get("kind", "<none>")
        self.tb.push("wiretap_sink_input", kind, event)

# A wrapper for SummarySink to capture its **input** (handle) and the **summary_emit** payload.
class SummarySinkProbe(SummarySink):
    def __init__(self, tb: TraceBuffer):
        super().__init__()
        self._tb = tb

    def handle(self, event: Dict[str, Any]):
        kind = event.get("kind", "<none>")
        self._tb.push("summary_sink_input", kind, event)
        return super().handle(event)

# ----------------------------
# L0 — Direct sink test (no schema/logger)
# ----------------------------

def test_L0_direct_sink_proves_per_agent_aggregation():
    """
    Feed SummarySink directly with clean Autogen events.
    This proves the sink logic independently of schema/manager.
    """
    tb = TraceBuffer()
    sink = SummarySink()

    summaries: List[Dict[str, Any]] = []

    def cap_emit(ev_type: str, **payload):
        if ev_type == "workflow_summary":
            summaries.append(payload)
            tb.push("summary_emit", ev_type, payload)

    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap_emit):
        # Start
        sink.handle({"kind": "collaboration_start", "framework": "autogen", "session_id": "S-A1"})
        # Streaming deltas — should be ignored
        sink.handle({"kind": "llm_response", "session_id": "S-A1", "agent_name": "a", "model": "m",
                     "status": "streaming", "tokens_prompt": 3, "tokens_completion": 1})
        sink.handle({"kind": "llm_response", "session_id": "S-A1", "agent_name": "a", "model": "m",
                     "status": "streaming", "tokens_prompt": 4, "tokens_completion": 2})
        # Final
        sink.handle({"kind": "llm_response", "session_id": "S-A1", "agent_name": "a", "model": "m",
                     "status": "success", "tokens_prompt": 100, "tokens_completion": 40, "cost_estimate": 0.002})
        # End
        sink.handle({"kind": "collaboration_completion", "session_id": "S-A1", "final_turn": 2})

    assert summaries, "No summary emitted at L0"
    s = summaries[-1]
    assert s["framework"] == "autogen"
    assert s["tokens"]["prompt"] == 100
    assert s["tokens"]["completion"] == 40
    assert s["tokens"]["total"] == 140
    assert s["llm_calls"] == 1
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert by_agent["a"]["models"] == ["m"]

# ----------------------------
# L1 — Pipeline (logger + schema)
# ----------------------------

@pytest.fixture
def fresh_logger_only_summary_and_wiretap():
    """
    Real logger pipeline, real schema validation.
    We install only WiretapSink and SummarySinkProbe so we can see:
      - what the manager sends to sinks
      - what the SummarySink saw
      - what the SummarySink emitted
    """
    tb = TraceBuffer()
    # capture final emit from summary sink
    summaries: List[Dict[str, Any]] = []

    def cap_emit(ev_type: str, **payload):
        tb.push("summary_emit", ev_type, payload)
        summaries.append({"type": ev_type, "payload": payload, "ts": time.time()})

    # replace emit used by SummarySink
    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap_emit):
        logger = get_logger()
        # isolate: remove all existing sinks
        logger.sink_manager.sinks = []
        # add wiretap + probed summary sink
        logger.sink_manager.register_sink(WiretapSink(tb))
        logger.sink_manager.register_sink(SummarySinkProbe(tb))
        yield logger, tb, summaries

def test_L1_pipeline_accepts_valid_and_rejects_invalid(fresh_logger_only_summary_and_wiretap):
    logger, tb, summaries = fresh_logger_only_summary_and_wiretap

    # VALID flow
    logger.emit("collaboration_start", session_id="S-P1", framework="autogen")
    logger.emit("llm_response", session_id="S-P1", agent_name="a", model="m",
                status="success", tokens_prompt=10, tokens_completion=5, cost_estimate=0.001)
    logger.emit("collaboration_completion", session_id="S-P1", final_turn=1)

    # INVALID llm_response (missing required 'status') — should be rejected by schema
    logger.emit("llm_response", session_id="S-P1", agent_name="a", model="m",
                tokens_prompt=10, tokens_completion=5)

    time.sleep(0.05)

    # What sinks saw:
    wiretap_kinds = tb.kinds_by_stage("wiretap_sink_input")
    summary_in_kinds = tb.kinds_by_stage("summary_sink_input")

    # Both taps should have seen start, valid llm_response, completion
    # The invalid llm_response should be rejected by schema validation before reaching sinks
    assert wiretap_kinds.count("collaboration_start") == 1
    assert wiretap_kinds.count("llm_response") == 1  # only the valid one reaches sinks
    assert wiretap_kinds.count("collaboration_completion") == 1

    assert summary_in_kinds == wiretap_kinds, "Summary saw different sequence than wiretap (unexpected)"

    # Summary emitted exactly once
    out = [e for e in summaries if e["type"] == "workflow_summary"]
    assert len(out) == 1
    s = out[-1]["payload"]
    assert s["session_id"] == "S-P1"
    assert s["tokens"]["total"] == 15
    assert s["llm_calls"] == 1

# ----------------------------
# L2 — End-to-end minimal workflow (LangGraph-style)
# ----------------------------

def test_L2_minimal_langgraph_workflow_trace(fresh_logger_only_summary_and_wiretap):
    logger, tb, summaries = fresh_logger_only_summary_and_wiretap

    # Minimal "workflow" using only standardized events
    # Use workflow_id for workflow events (not session_id)
    logger.emit("workflow_start", workflow_id="W-1", workflow_name="wf", framework="langgraph")
    # A couple of node events are optional; include to verify they pass through, but sink ignores them.
    logger.emit("node_start", workflow_id="W-1", node_name="Fetch")
    logger.emit("node_end",   workflow_id="W-1", node_name="Fetch", success=True)

    # Streaming deltas — dropped by sink but should appear in taps
    logger.emit("llm_response", workflow_id="W-1", agent_name="planner", model="gpt-4o",
                status="streaming", tokens_prompt=2, tokens_completion=1)
    logger.emit("llm_response", workflow_id="W-1", agent_name="planner", model="gpt-4o",
                status="streaming", tokens_prompt=3, tokens_completion=1)

    # Final — counted
    logger.emit("llm_response", workflow_id="W-1", agent_name="planner", model="gpt-4o",
                status="success", tokens_prompt=60, tokens_completion=20, cost_estimate=0.002)

    logger.emit("workflow_end", workflow_id="W-1", workflow_name="wf", success=True)

    time.sleep(0.05)

    # Debug: Let's see what summaries were actually emitted
    print(f"\nDEBUG: Found {len(summaries)} summaries:")
    for i, summary in enumerate(summaries):
        print(f"  Summary {i}: {summary['type']} - {summary['payload'].get('session_id', 'NO_SESSION_ID')}")

    # 1) What reached sinks (wiretap)?
    tap_llm_events = [t for t in tb.of_stage("wiretap_sink_input") if t.kind == "llm_response"]
    assert len(tap_llm_events) == 3, "All three llm_response events should reach sinks"

    # 2) What SummarySink saw?
    sink_llm_events = [t for t in tb.of_stage("summary_sink_input") if t.kind == "llm_response"]
    assert len(sink_llm_events) == 3, "Summary saw all llm_response events"

    # 3) What SummarySink emitted?
    out = [e for e in summaries if e["type"] == "workflow_summary"]
    assert len(out) == 1, f"Exactly one summary expected, got {len(out)}"
    s = out[-1]["payload"]

    assert s["framework"] == "langgraph"
    assert s["session_id"] == "W-1"  # SummarySink should map workflow_id to session_id
    assert s["tokens"]["prompt"] == 60
    assert s["tokens"]["completion"] == 20
    assert s["tokens"]["total"] == 80
    assert s["llm_calls"] == 1
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert by_agent["planner"]["models"] == ["gpt-4o"]

# ----------------------------
# Bonus: explicit rejection trace
# ----------------------------

def test_L1_rejection_reason_is_visible_via_logger_output(fresh_logger_only_summary_and_wiretap, capsys):
    """
    Intentionally emit a malformed llm_response and capture stdout/stderr logs
    to assert the schema error message appears. This confirms *why* it was dropped.
    """
    logger, tb, _ = fresh_logger_only_summary_and_wiretap
    sid = "S-BAD"
    logger.emit("collaboration_start", session_id=sid, framework="autogen")
    # Missing required 'status'
    logger.emit("llm_response", session_id=sid, agent_name="x", model="y", tokens_prompt=1, tokens_completion=1)
    logger.emit("collaboration_completion", session_id=sid, final_turn=1)

    time.sleep(0.05)
    # Wiretap should see only start + completion because the invalid LLM event is rejected pre-sink
    seen = tb.kinds_by_stage("wiretap_sink_input")
    assert seen == ["collaboration_start", "collaboration_completion"]

    # Optionally assert that the schema error was printed
    captured = capsys.readouterr()
    assert "Schema validation failed for llm_response" in (captured.out + captured.err)
