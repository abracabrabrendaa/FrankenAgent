# tests/diagnostics/test_langgraph_summary_e2e.py
import time
import pprint
from core.tools.logging.manager import get_logger
from core.tools.logging.sinks.summary_sink import SummarySink
from tests.helpers.wiretap import WiretapSink

def test_langgraph_summary_end_to_end_diagnostic():
    """
    Run a tiny LangGraph-shaped flow and assert the three invariants that must hold:
      (A) workflow_end is emitted with same workflow_id
      (B) at least one final llm_response (status != "streaming") with same workflow_id
      (C) a workflow_summary is emitted for that workflow_id
    If any fails, print a trace of what actually flowed through the logger.
    """
    workflow_id = "WF_DIAG_1"
    logger = get_logger()

    # Ensure SummarySink is present (idempotent register if your manager supports it; ignore if already attached)
    logger.sink_manager.register_sink(SummarySink())

    # Attach a wiretap ONLY for this workflow id
    tap = WiretapSink(session_key="workflow_id", session_id=workflow_id)
    logger.sink_manager.register_sink(tap)

    # --- Emit a minimal real flow (LangGraph, no streaming) ---
    logger.emit("workflow_start", workflow_id=workflow_id, workflow_name="diag", framework="langgraph")
    logger.emit("llm_response",  workflow_id=workflow_id, agent_name="planner",
                model="gpt-4o", status="success", tokens_prompt=12, tokens_completion=3, cost_estimate=0.0005)
    logger.emit("workflow_end",   workflow_id=workflow_id, workflow_name="diag", success=True)

    # Allow sinks to process
    time.sleep(0.1)

    # --- Diagnostics ---
    ok_end     = tap.seen("workflow_end")
    ok_finals  = len(tap.finals()) > 0
    summary    = tap.latest_summary()
    ok_summary = summary is not None

    # If anything failed, dump the observed pipeline
    if not (ok_end and ok_finals and ok_summary):
        print("\n==== PIPELINE TRACE (wiretap) ====")
        pprint.pp(tap.dump())
        print("==================================\n")

    assert ok_end,     "No workflow_end observed for the same workflow_id."
    assert ok_finals,  "No final llm_response observed (status should not be 'streaming')."
    assert ok_summary, "No workflow_summary was emitted."
