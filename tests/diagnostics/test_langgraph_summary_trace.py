#!/usr/bin/env python3
"""
LangGraph-only summary pipeline diagnostics:
- No session_id, only workflow_id
- No streaming; final-only LLM responses
- Verifies per-agent/model token aggregation and end-of-run summary
"""

import time
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

import pytest
from unittest.mock import patch

from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.manager import get_logger
from core.tools.logging.base import BaseSink


# ----------------------------
# Utilities: trace buffers/taps
# ----------------------------

@dataclass
class TraceEvt:
    stage: str            # 'wiretap_input' | 'summary_input' | 'summary_emit'
    kind: str
    payload: Dict[str, Any]
    ts: float

class TraceBuf:
    def __init__(self):
        self._events: List[TraceEvt] = []

    def push(self, stage: str, kind: str, payload: Dict[str, Any], ts: Optional[float] = None):
        self._events.append(TraceEvt(stage, kind, dict(payload), ts or time.time()))

    def of_stage(self, stage: str) -> List[TraceEvt]:
        return [e for e in self._events if e.stage == stage]

    def kinds(self, stage: str) -> List[str]:
        return [e.kind for e in self.of_stage(stage)]

class WiretapSink(BaseSink):
    """A sink that records whatever the sink manager delivers to sinks."""
    def __init__(self, tb: TraceBuf):
        super().__init__()
        self.tb = tb
    def handle(self, event: Dict[str, Any]):
        self.tb.push("wiretap_input", event.get("kind", "<none>"), event)

class SummarySinkProbe(SummarySink):
    """Wrap SummarySink to record its inputs and outputs."""
    def __init__(self, tb: TraceBuf):
        super().__init__()
        self._tb = tb
    def handle(self, event: Dict[str, Any]):
        self._tb.push("summary_input", event.get("kind", "<none>"), event)
        return super().handle(event)


# ----------------------------
# Fixtures
# ----------------------------

@pytest.fixture
def fresh_logger_langgraph():
    """Fresh logger with only Wiretap + SummarySinkProbe registered."""
    tb = TraceBuf()
    out_summaries: List[Dict[str, Any]] = []

    def cap_emit(ev_type: str, **payload):
        if ev_type == "workflow_summary":
            tb.push("summary_emit", ev_type, payload)
            out_summaries.append(payload)

    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap_emit):
        lg = get_logger()
        # isolate: remove any previously registered sinks
        lg.sink_manager.sinks = []
        lg.sink_manager.register_sink(WiretapSink(tb))
        lg.sink_manager.register_sink(SummarySinkProbe(tb))
        yield lg, tb, out_summaries


# ----------------------------
# L0 — Direct sink unit test (no logger/schema)
# ----------------------------

def test_L0_direct_sink_langgraph_per_agent():
    """Prove SummarySink aggregates LangGraph final-only LLM responses (no streaming)."""
    sink = SummarySink()
    summaries: List[Dict[str, Any]] = []

    def cap_emit(ev_type: str, **payload):
        if ev_type == "workflow_summary":
            summaries.append(payload)

    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap_emit):
        # Start
        sink.handle({"kind": "workflow_start", "workflow_id": "WF-1", "workflow_name": "wf", "framework": "langgraph"})
        # Final-only LLM usage (two agents)
        sink.handle({"kind": "llm_response", "workflow_id": "WF-1", "agent_name": "planner",
                     "model": "gpt-4o", "status": "success", "tokens_prompt": 60, "tokens_completion": 20,
                     "cost_estimate": 0.002})
        sink.handle({"kind": "llm_response", "workflow_id": "WF-1", "agent_name": "runner",
                     "model": "gpt-4o-mini", "status": "success", "tokens_prompt": 15, "tokens_completion": 5,
                     "cost_estimate": 0.0005})
        # End
        sink.handle({"kind": "workflow_end", "workflow_id": "WF-1", "workflow_name": "wf", "success": True})

    assert summaries, "No summary emitted"
    s = summaries[-1]
    assert s["session_id"] == "WF-1"
    assert s["framework"] == "langgraph"
    # totals
    assert s["tokens"]["prompt"] == 75
    assert s["tokens"]["completion"] == 25
    assert s["tokens"]["total"] == 100
    # per-agent
    agents = {a["agent"]: a for a in s["agents"]}
    assert agents["planner"]["tokens"]["total"] == 80  # 60+20
    assert agents["runner"]["tokens"]["total"] == 20   # 15+5
    assert agents["planner"]["models"] == ["gpt-4o"]
    assert agents["runner"]["models"] == ["gpt-4o-mini"]


# ----------------------------
# L1 — Real pipeline (logger + schema)
# ----------------------------

def test_L1_pipeline_trace_langgraph_simple(fresh_logger_langgraph):
    """Trace pipeline: what reaches sinks and what the SummarySink emits (LangGraph, no streaming)."""
    lg, tb, out = fresh_logger_langgraph

    lg.emit("workflow_start", workflow_id="WF-2", workflow_name="wf", framework="langgraph")

    # (Optional) node events pass to sinks but are ignored by SummarySink aggregation
    lg.emit("node_start", workflow_id="WF-2", node_name="Fetch")
    lg.emit("node_end",   workflow_id="WF-2", node_name="Fetch", success=True)

    lg.emit("llm_response", workflow_id="WF-2", agent_name="planner",
            model="gpt-4o", status="success", tokens_prompt=40, tokens_completion=10, cost_estimate=0.001)
    lg.emit("llm_response", workflow_id="WF-2", agent_name="runner",
            model="gpt-4o", status="success", tokens_prompt=10, tokens_completion=5, cost_estimate=0.0003)

    lg.emit("workflow_end", workflow_id="WF-2", workflow_name="wf", success=True)

    time.sleep(0.05)

    # Wiretap saw everything the sink manager delivered
    wire_kinds = tb.kinds("wiretap_input")
    assert wire_kinds == [
        "workflow_start",
        "node_start",
        "node_end",
        "llm_response",
        "llm_response",
        "workflow_end",
    ]

    # SummarySink saw identical sequence
    sum_in_kinds = tb.kinds("summary_input")
    assert sum_in_kinds == wire_kinds

    # Summary emitted exactly one end-of-run summary
    assert len(out) == 1
    s = out[-1]
    assert s["session_id"] == "WF-2"
    assert s["framework"] == "langgraph"
    assert s["tokens"]["total"] == (40+10) + (10+5)  # 65
    # per-agent
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert by_agent["planner"]["tokens"]["total"] == 50
    assert by_agent["runner"]["tokens"]["total"] == 15


def test_L1_pipeline_multi_calls_same_agent(fresh_logger_langgraph):
    """
    Same agent makes two final-only LLM calls. Ensure totals fold correctly.
    """
    lg, tb, out = fresh_logger_langgraph

    lg.emit("workflow_start", workflow_id="WF-3", workflow_name="wf", framework="langgraph")

    # two finals for the same agent (no streaming in LangGraph mode for this test)
    lg.emit("llm_response", workflow_id="WF-3", agent_name="planner",
            model="gpt-4o", status="success", tokens_prompt=20, tokens_completion=5)
    lg.emit("llm_response", workflow_id="WF-3", agent_name="planner",
            model="gpt-4o", status="success", tokens_prompt=10, tokens_completion=5)

    lg.emit("workflow_end", workflow_id="WF-3", workflow_name="wf", success=True)
    time.sleep(0.05)

    assert len(out) == 1
    s = out[-1]
    assert s["tokens"]["total"] == 40  # (20+5) + (10+5)
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert by_agent["planner"]["llm_calls"] == 2
    assert by_agent["planner"]["tokens"]["prompt"] == 30
    assert by_agent["planner"]["tokens"]["completion"] == 10


def test_L1_pipeline_rejection_visible_and_non_leaking(fresh_logger_langgraph, capsys):
    """
    Emit a malformed LLM event (missing required 'status') and verify:
    - schema rejects it with an error message
    - it never reaches sinks (wiretap & summary_input miss it)
    - summary still emits at workflow_end with tokens from only valid events
    """
    lg, tb, out = fresh_logger_langgraph

    lg.emit("workflow_start", workflow_id="WF-4", workflow_name="wf", framework="langgraph")

    # VALID
    lg.emit("llm_response", workflow_id="WF-4", agent_name="planner",
            model="gpt-4o", status="success", tokens_prompt=10, tokens_completion=5)

    # INVALID: missing status -> should be dropped by schema
    lg.emit("llm_response", workflow_id="WF-4", agent_name="planner",
            model="gpt-4o", tokens_prompt=100, tokens_completion=100)

    lg.emit("workflow_end", workflow_id="WF-4", workflow_name="wf", success=True)
    time.sleep(0.05)

    # Wiretap did NOT see the invalid llm_response
    llm_seen_wire = [e for e in tb.of_stage("wiretap_input") if e.kind == "llm_response"]
    assert len(llm_seen_wire) == 1

    # SummarySink input also saw only the valid one
    llm_seen_sum = [e for e in tb.of_stage("summary_input") if e.kind == "llm_response"]
    assert len(llm_seen_sum) == 1

    # One summary, totals reflect only the valid event
    assert len(out) == 1
    s = out[-1]
    assert s["tokens"]["total"] == 15

    # Confirm schema error surfaced to output (stdout/stderr)
    captured = capsys.readouterr()
    assert "Schema validation failed for llm_response" in (captured.out + captured.err)
