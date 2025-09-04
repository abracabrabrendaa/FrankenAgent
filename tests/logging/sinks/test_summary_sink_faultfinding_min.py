#!/usr/bin/env python3
import time
import pytest
from unittest.mock import patch

from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.core.manager import get_logger


class Capture:
    def __init__(self):
        self.events = []
    def emit(self, event_type: str, **payload):
        self.events.append({"type": event_type, "payload": payload, "ts": time.time()})
    def last_summary(self):
        s = [e for e in self.events if e["type"] == "workflow_summary"]
        return s[-1]["payload"] if s else None


@pytest.fixture
def logger_summary_only():
    lg = get_logger()
    lg.sink_manager.sinks = []           # isolate
    lg.sink_manager.register_sink(SummarySink())
    return lg

@pytest.fixture
def cap_emit():
    cap = Capture()
    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap.emit):
        yield cap


def _emit_min_autogen(lg, sid: str, *, status: str):
    """Schema-compliant minimal Autogen run with a single llm_response."""
    lg.emit("collaboration_start", session_id=sid, framework="autogen")
    # NOTE: 'status' is REQUIRED by schema; do NOT send streaming_final (schema rejects it)
    lg.emit("llm_response",
            session_id=sid,
            agent_name="agent",
            model="gpt-4",
            status=status,                 # 'streaming' vs 'success'
            tokens_prompt=10,
            tokens_completion=2)
    lg.emit("collaboration_completion", session_id=sid, final_turn=1)  # final_turn is REQUIRED


def test_autogen_status_success_counts(logger_summary_only, cap_emit):
    """Control: status='success' should produce a summary with totals=12."""
    lg = logger_summary_only
    _emit_min_autogen(lg, "S-OK", status="success")
    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None, "No workflow_summary emitted"
    assert s["framework"] == "autogen"
    assert s["tokens"]["total"] == 12
    assert s["llm_calls"] == 1


@pytest.mark.xfail(reason="Sink ignores status='streaming'; counts tokens anyway (expected bug).")
def test_autogen_status_streaming_should_not_count(logger_summary_only, cap_emit):
    """
    Diagnostic: with status='streaming' the schema is satisfied,
    but current sink will STILL count (because it keys on streaming_final only).
    This xfails to surface the mismatch without patching sink code.
    """
    lg = logger_summary_only
    _emit_min_autogen(lg, "S-STREAM", status="streaming")
    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None, "No workflow_summary emitted"
    # Desired behavior would be 0; current behavior is 12 → xfail documents gap.
    assert s["tokens"]["total"] == 0


def test_completion_requires_final_turn(logger_summary_only, cap_emit):
    """
    Demonstrates that omitting final_turn blocks summary emission at the schema layer.
    First run omits final_turn (no summary). Second run includes it (summary appears).
    """
    lg = logger_summary_only

    # Case A: missing final_turn -> schema rejects event -> no summary
    lg.emit("collaboration_start", session_id="S-NOFINAL", framework="autogen")
    lg.emit("llm_response", session_id="S-NOFINAL",
            agent_name="a", model="m", status="success", tokens_prompt=1, tokens_completion=1)
    lg.emit("collaboration_completion", session_id="S-NOFINAL")  # <-- missing final_turn
    time.sleep(0.05)
    assert cap_emit.last_summary() is None, "Summary should NOT emit without final_turn"

    # Case B: with final_turn -> summary emits
    lg.emit("collaboration_start", session_id="S-FINAL", framework="autogen")
    lg.emit("llm_response", session_id="S-FINAL",
            agent_name="a", model="m", status="success", tokens_prompt=2, tokens_completion=3)
    lg.emit("collaboration_completion", session_id="S-FINAL", final_turn=2)
    time.sleep(0.05)
    s = cap_emit.last_summary()
    assert s is not None and s["session_id"] == "S-FINAL"
    assert s["tokens"]["total"] == 5
