#!/usr/bin/env python3
"""
Fault-finding tests for SummarySink (no code changes required).
These assert CURRENT behavior to reveal pipeline issues.
"""

import time
import pytest
from unittest.mock import patch

from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.core.manager import get_logger


# ---------- helpers ----------

class Capture:
    def __init__(self):
        self.events = []

    def emit(self, event_type: str, **payload):
        self.events.append({"type": event_type, "payload": payload, "ts": time.time()})

    def summaries(self):
        return [e for e in self.events if e["type"] == "workflow_summary"]

    def last_summary(self):
        s = self.summaries()
        return s[-1]["payload"] if s else None


@pytest.fixture
def logger_summary_only():
    """Fresh logger with ONLY SummarySink (avoids EnvProbe/Display noise)."""
    logger = get_logger()
    logger.sink_manager.sinks = []
    logger.sink_manager.register_sink(SummarySink())
    return logger


@pytest.fixture
def cap_emit():
    cap = Capture()
    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap.emit):
        yield cap


# ---------- tests ----------

@pytest.mark.parametrize(
    "status,should_count",
    [
        ("success", True),      # final response -> counts
        ("streaming", False),   # streaming delta -> should NOT count
        ("error", True),        # error response -> counts (it's final)
        ("pending", True),      # other status -> counts (assume final)
    ]
)
def test_llm_status_marker_matrix(logger_summary_only, cap_emit, status, should_count):
    """
    Reveals whether finals are being dropped when status='streaming' vs status='success'.
    This tests the actual streaming logic used by the SummarySink.
    """
    lg = logger_summary_only
    sid = "S-MATRIX"
    lg.emit("collaboration_start", session_id=sid, framework="autogen")

    # Use REAL schema fields
    lg.emit("llm_response", 
            session_id=sid, 
            agent_name="agent", 
            model="gpt-4", 
            status=status,  # ✅ REAL field
            tokens_prompt=10, 
            tokens_completion=2)

    lg.emit("collaboration_completion", session_id=sid, final_turn=1)  # ✅ REAL field
    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None, "No workflow_summary emitted"

    total = s["tokens"]["total"]
    if should_count:
        assert total == 12, f"Expected tokens counted (12), got {total}"
    else:
        assert total == 0, f"Expected tokens dropped (0), got {total}"


from tests.helpers.fresh_logger import get_fresh_logger

def test_duplicate_sink_registration_emits_twice(cap_emit):
    """
    Demonstrates duplicate SummarySink registration risk: two summaries for one session.
    If this fails, your bootstrap now prevents duplicates (good).
    """
    logger = get_fresh_logger()
    # Register exactly two SummarySink instances
    logger.sink_manager.register_sink(SummarySink())
    logger.sink_manager.register_sink(SummarySink())

    sid = "S-DUP"
    logger.emit("workflow_start", workflow_id=sid, workflow_name="test_workflow", framework="langgraph")
    logger.emit("llm_response", workflow_id=sid, agent_name="planner",
                model="gpt-4o", status="success", tokens_prompt=10, tokens_completion=5)
    logger.emit("workflow_end", workflow_id=sid, workflow_name="test_workflow", success=True)

    time.sleep(0.05)
    summaries = cap_emit.summaries()
    assert len(summaries) == 2, f"Expected 2 summaries due to duplicate sinks; got {len(summaries)}"
    totals = {s['payload']['tokens']['total'] for s in summaries}
    assert totals == {15}


def test_tokens_missing_are_ignored(logger_summary_only, cap_emit):
    """
    If upstream schema/validator strips token fields or renames them,
    SummarySink will emit totals=0. This test reproduces that condition.
    """
    lg = logger_summary_only
    sid = "S-NOTOK"
    lg.emit("workflow_start", workflow_id=sid, workflow_name="test_workflow", framework="langgraph")  # ✅ REAL field
    # LLM response *without* tokens_* fields
    lg.emit("llm_response", workflow_id=sid, agent_name="runner", model="gpt-4o", status="success")  # ✅ REAL field
    lg.emit("workflow_end", workflow_id=sid, workflow_name="test_workflow", success=True)  # ✅ REAL field

    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s["tokens"]["total"] == 0, "Sink should report 0 if tokens_* are missing"
    # This flags an upstream issue if your real runs show 0 totals unexpectedly.


def test_agent_aliasing_without_agent_name(logger_summary_only, cap_emit):
    """
    Verifies 'agent' (not agent_name) is still aggregated via alias.
    If this fails, real runs using 'agent' will look empty per-agent.
    """
    lg = logger_summary_only
    sid = "S-ALIAS"
    lg.emit("collaboration_start", session_id=sid, framework="autogen")
    lg.emit("llm_response", session_id=sid, agent="alias_only",
            model="gpt-4", status="success", tokens_prompt=9, tokens_completion=1)  # ✅ REAL field
    lg.emit("collaboration_completion", session_id=sid, final_turn=1)  # ✅ REAL field

    time.sleep(0.05)
    s = cap_emit.last_summary()
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert "alias_only" in by_agent, f"Expected agent from 'agent' alias, got agents={list(by_agent)}"
    assert by_agent["alias_only"]["tokens"]["total"] == 10


def test_schema_renamed_token_fields_are_invisible(logger_summary_only, cap_emit):
    """
    Simulate upstream renaming (e.g., 'prompt_tokens'/'completion_tokens').
    Sink should not count them, exposing a schema drift problem.
    """
    lg = logger_summary_only
    sid = "S-REN"
    lg.emit("workflow_start", workflow_id=sid, workflow_name="test_workflow", framework="langgraph")  # ✅ REAL field
    lg.emit("llm_response", workflow_id=sid, agent_name="runner", model="x", status="success",
            prompt_tokens=11, completion_tokens=3)  # wrong field names on purpose
    lg.emit("workflow_end", workflow_id=sid, workflow_name="test_workflow", success=True)  # ✅ REAL field

    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s["tokens"]["total"] == 0, "Unexpectedly counted renamed token fields; schema drift is being masked"


def test_isolated_sessions_with_explicit_frameworks(cap_emit):
    """Clean, schema-correct: emit one llm_response per framework and verify isolation."""
    lg = get_fresh_logger()
    lg.sink_manager.register_sink(SummarySink())

    # Start both sessions
    lg.emit("collaboration_start", session_id="S-A3", framework="autogen")
    lg.emit("workflow_start", workflow_id="S-L4", workflow_name="wf", framework="langgraph")

    # Emit separate llm_response for each framework
    lg.emit("llm_response", session_id="S-A3", framework="autogen",
            agent_name="mixA", model="mA", status="success", tokens_prompt=5, tokens_completion=5)
    lg.emit("llm_response", workflow_id="S-L4", framework="langgraph",
            agent_name="mixL", model="mL", status="success", tokens_prompt=7, tokens_completion=3)

    # End both
    lg.emit("collaboration_completion", session_id="S-A3", final_turn=1)
    lg.emit("workflow_end", workflow_id="S-L4", workflow_name="wf", success=True)

    time.sleep(0.05)
    summaries = {e["payload"]["session_id"]: e["payload"] for e in cap_emit.summaries()[-2:]}
    assert set(summaries.keys()) == {"S-A3", "S-L4"}
    assert summaries["S-A3"]["tokens"]["total"] == 10
    assert summaries["S-L4"]["tokens"]["total"] == 10  # 7+3


import pytest

@pytest.mark.xfail(reason="Ambiguous producer: event carries both IDs; sink chooses ONE by rule.")
def test_ambiguous_llm_event_with_both_ids_xfail(cap_emit):
    """
    Deliberately ambiguous producer: one llm_response has both session_id and workflow_id.
    The sink binds by its rule (e.g., prefers session_id first), so only one summary will have tokens.
    This xfails to capture/document that behavior instead of asserting impossible 'both'.
    """
    lg = get_fresh_logger()
    lg.sink_manager.register_sink(SummarySink())

    lg.emit("collaboration_start", session_id="S-A3", framework="autogen")
    lg.emit("workflow_start", workflow_id="S-L4", workflow_name="wf", framework="langgraph")

    # BAD producer: both IDs in a single event
    lg.emit("llm_response", session_id="S-A3", workflow_id="S-L4",
            agent_name="mix", model="m", status="success", tokens_prompt=5, tokens_completion=5)

    lg.emit("collaboration_completion", session_id="S-A3", final_turn=1)
    lg.emit("workflow_end", workflow_id="S-L4", workflow_name="wf", success=True)

    time.sleep(0.05)
    summaries = {e["payload"]["session_id"]: e["payload"] for e in cap_emit.summaries()[-2:]}
    # Desired (but unrealistic) assertion would be both updated; mark xfail to document actual behavior.
    assert set(summaries.keys()) == {"S-A3", "S-L4"}
    assert summaries["S-A3"]["tokens"]["total"] == 10
    assert summaries["S-L4"]["tokens"]["total"] == 10
