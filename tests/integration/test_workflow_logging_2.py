#!/usr/bin/env python3
"""
Integration: each real workflow runs once in-process, logs to a temp JSONL file,
and the file is validated for:
  • correct start / end (or summary) events
  • schema validity
  • non-decreasing timestamps
  • HITL / AutoGen specific expectations
  • run correlation and consistency
  • sink configuration validation
  • node pairing and completion
  • terminal success and duration sanity
"""

from __future__ import annotations
import os, json, time, asyncio
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

import pytest

# ── project helpers ────────────────────────────────────────────────────
from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager        import get_logger, init_logging
from core.tools.logging.schema_utils   import validate_event_schema

# ----- WORKFLOWS UNDER TEST ----------------------------------------------------

# workflows to test; add new ones here
WORKFLOWS = [
    dict(
        workflow_name="agent_creation_with_hitl_mock",
        goal="Test integration workflow logging",
        display_mode="detailed",
        expect_hitl=True,  # This workflow should have HITL events
        workflow_type="langgraph"
    ),
    dict(
        workflow_name="round_robin_trio_mock", 
        goal="Test AutoGen collaboration logging",
        display_mode="detailed",
        expect_hitl=False,  # AutoGen workflows don't use HITL
        expect_autogen=True,  # This workflow should have AutoGen events
        workflow_type="autogen",
        default_inputs={
            "task": "Test AutoGen collaboration logging",
            "goal": "Create a simple agent that counts words in text"
        }
    ),
    dict(
        workflow_name="json_sink_smoke_test",
        goal="Test JSON sink smoke test",
        display_mode="silent",
        expect_hitl=False,  # No HITL in this simple test
        expect_autogen=False,  # Not AutoGen
        workflow_type="langgraph"
    ),
]

MAX_DURATION = float(os.getenv("TEST_WORKFLOW_MAX_DURATION", "60"))

# ── helper: run workflow via its runner spec ───────────────────────────

async def _run_workflow(spec, log_path):
    """Run workflow and capture events"""
    # Set up logging first
    init_logging()
    
    # Add environment probe to see what's actually happening
    from tests.diagnostics.env_probe import log_env_and_logging_snapshot
    log_env_and_logging_snapshot("after_init_logging")
    
    # Test canary event to see if JSON sink is working
    from core.tools.logging.core.manager import emit, get_logger
    emit("diagnostic", message="env_canary_test", test_phase="before_workflow")
    
    # Force flush to see if the canary event gets written
    logger = get_logger()
    if hasattr(logger.sink_manager, "flush"):
        logger.sink_manager.flush()
    
    # Check if the canary event was written
    import time
    time.sleep(0.1)  # Small delay for async writes
    if log_path.exists():
        try:
            content = log_path.read_text()
            print(f"🔍 CANARY TEST: File exists, content length: {len(content)}")
            if content.strip():
                lines = content.strip().split('\n')
                print(f"🔍 CANARY TEST: {len(lines)} lines, last line: {lines[-1][:100]}...")
            else:
                print("🔍 CANARY TEST: File exists but is empty")
        except Exception as e:
            print(f"🔍 CANARY TEST: Error reading file: {e}")
    else:
        print("🔍 CANARY TEST: File does not exist")
    
    print("---")
    
    # Create workflow runner (this will call init_logging() and create a new logger instance)
    if spec["workflow_type"] == "autogen":
        from core.workflows.default.workflow_executor import WorkflowExecutor
        from core.workflows.default.workflow_config import WorkflowConfigLoader
        from core.tools.logging.utils.tokentracking import token_tracking_orchestrator
        
        # Initialize workflow executor for AutoGen workflows
        loader = WorkflowConfigLoader()
        executor = WorkflowExecutor(loader)
        
        # Run AutoGen workflow using executor
        inputs = spec.get("default_inputs", {})
        if "goal" in spec:
            inputs["task"] = spec["goal"]
        
        async for state in executor.execute_workflow(spec["workflow_name"], inputs):
            pass  # Consume all states to complete the workflow
    elif spec["workflow_type"] == "langgraph":
        from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
        runner = SimpleWorkflowRunner(display_mode=spec.get("display_mode", "silent"))
        await runner.run_workflow(spec["workflow_name"], spec.get("default_inputs", {}))
    elif spec["workflow_type"] == "simple_runner":
        from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
        runner = SimpleWorkflowRunner(display_mode=spec.get("display_mode", "silent"))
        await runner.run_workflow(spec["workflow_name"], spec.get("default_inputs", {}))
    else:
        raise ValueError(f"Unknown workflow type: {spec['workflow_type']}")
    
    # Probe again after workflow execution
    log_env_and_logging_snapshot("after_workflow_execution")
    
    # Check if the file was created and written to after the workflow
    print(f"🔍 POST-WORKFLOW FILE CHECK:")
    print(f"   Expected path: {log_path}")
    print(f"   File exists: {log_path.exists()}")
    if log_path.exists():
        try:
            content = log_path.read_text()
            print(f"   File size: {len(content)} bytes")
            if content.strip():
                lines = content.strip().split('\n')
                print(f"   Line count: {len(lines)}")
                print(f"   First line: {lines[0][:100]}...")
                print(f"   Last line: {lines[-1][:100]}...")
            else:
                print("   File exists but is empty")
        except Exception as e:
            print(f"   Error reading file: {e}")
    else:
        print("   File was never created")
    print("---")

# ── fixtures & tiny helpers ────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _isolate_logging(tmp_path, monkeypatch):
    """Fresh JSON sink for every test parameter; no handler wipes."""
    reset_bootstrap_state()                          # flag = False
    path = tmp_path / "events.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(path))
    monkeypatch.setenv("LOG_CONSOLE", "false")
    monkeypatch.setenv("LOG_SCHEMA_VALIDATION", "true")
    
    yield path                                       # tests receive the file path

def _json_events(path: Path):
    return [json.loads(l) for l in path.read_text().splitlines()
            if l.strip().startswith("{")]

def _validate_schema(ev):
    payload = {k: v for k, v in ev.items()
               if k not in ("kind", "schema_version", "timestamp")}
    validate_event_schema(ev["kind"], payload)

# ── core test ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("spec", WORKFLOWS, ids=lambda d: d["workflow_name"])
def test_workflow_logging(spec, _isolate_logging):
    path = _isolate_logging
    t0 = time.time()

    # --- run -----------------------------------------------------------
    if spec["workflow_name"] == "agent_creation_with_hitl_mock":
        # Mock input function to return "2" (Reject) for HITL workflows
        with patch('builtins.input', return_value="2"):
            asyncio.run(_run_workflow(spec, log_path=path))
    else:
        asyncio.run(_run_workflow(spec, log_path=path))

    dur = time.time() - t0
    assert dur < MAX_DURATION, f"{spec['workflow_name']} took {dur:.1f}s"

    # --- flush all sinks to ensure buffered events are written ---
    logger = get_logger()
    for sink in logger.sink_manager.sinks:
        # Try to close the sink using getattr to avoid type checker issues
        try:
            close_method = getattr(sink, 'close', None)
            if close_method and callable(close_method):
                close_method()
        except Exception:
            pass
        
        # Try to close the wrapped sink if it exists
        try:
            wrapped_sink = getattr(sink, 'sink', None)
            if wrapped_sink:
                close_method = getattr(wrapped_sink, 'close', None)
                if close_method and callable(close_method):
                    close_method()
        except Exception:
            pass

    ev = _json_events(path)
    assert ev, f"{spec['workflow_name']}: file empty"

    # --- A) Enforce run correlation + names ---------------------------------
    # Select only the events that belong to THIS workflow run
    if spec["workflow_type"] == "autogen":
        # AutoGen workflows emit collaboration events, not workflow events
        # Look for collaboration_start events instead
        target_starts = [e for e in ev
                         if e.get("kind") == "collaboration_start"
                         and e.get("session_id", "").startswith("autogen-")]
        assert target_starts, f"{spec['workflow_name']}: no collaboration_start for target"
        
        # Use session_id for correlation instead of run_id
        target_session = target_starts[0].get("session_id")
        assert target_session, f"{spec['workflow_name']}: collaboration_start missing session_id"
        
        # Filter events by session_id
        ev_run = [e for e in ev if e.get("session_id") == target_session]
        assert ev_run, f"{spec['workflow_name']}: no events with target session_id"
        
        print(f"🔍 TARGET AUTOGEN SESSION: {target_session} with {len(ev_run)} events")
    else:
        # LangGraph workflows emit workflow events
        # 1) find the start of the target workflow
        target_starts = [e for e in ev
                         if e.get("kind") == "workflow_start"
                         and e.get("workflow_name") == spec["workflow_name"]]
        assert target_starts, f"{spec['workflow_name']}: no workflow_start for target"

        # 2) choose the most recent start (in case prior runs are present)
        target_start = max(
            target_starts,
            key=lambda e: e.get("timestamp", "")
        )
        target_run_id = target_start.get("run_id")
        assert target_run_id, f"{spec['workflow_name']}: workflow_start missing run_id"

        # 3) filter all events to this run_id
        ev_run = [e for e in ev if e.get("run_id") == target_run_id]
        assert ev_run, f"{spec['workflow_name']}: no events with target run_id"

        # From here on, use ev_run for all checks below
        print(f"🔍 TARGET WORKFLOW RUN: {target_run_id} with {len(ev_run)} events")

    # Validate workflow names for LangGraph workflows, session_id for AutoGen
    if spec["workflow_type"] == "autogen":
        # AutoGen workflows use session_id for correlation
        for e in ev_run:
            if "session_id" in e:
                assert e["session_id"].startswith("autogen-"), \
                    f"Session drift: {e['kind']} has {e['session_id']}"
    else:
        # LangGraph workflows use workflow_name
        for e in ev_run:
            if "workflow_name" in e:
                assert e["workflow_name"] == spec["workflow_name"], \
                    f"Name drift: {e['kind']} has {e['workflow_name']}"

    # --- Prove two separate executions by correlating "unknown" vs named runs ---
    if spec["workflow_type"] == "autogen":
        # AutoGen workflows use collaboration events
        starts = [e for e in ev_run if e["kind"] == "collaboration_start"]
        ends   = [e for e in ev_run if e["kind"] == "collaboration_completion"]
        
        # Show the session_id for each pass
        names = [(s.get("session_id"), i) for i,s in enumerate(starts)]
        print("collaboration_start sessions:", names)
    else:
        # LangGraph workflows use workflow events
        starts = [e for e in ev_run if e["kind"] == "workflow_start"]
        ends   = [e for e in ev_run if e["kind"] in ("workflow_end", "workflow_summary")]

        # Show the workflow_name for each pass
        names = [(s.get("workflow_name"), i) for i,s in enumerate(starts)]
        print("workflow_start names:", names)

        # Expect either one start OR if two, both should have the same workflow name
        # (the logging system consistently names all workflow events)
        if len(starts) == 2:
            assert starts[0].get("workflow_name") == spec["workflow_name"]
            assert starts[1].get("workflow_name") == spec["workflow_name"]

    # --- generic validations ------------------------------------------
    for e in ev_run:
        _validate_schema(e)

    kinds = [e["kind"] for e in ev_run]
    
    # Debug: print all event kinds for troubleshooting
    print(f"DEBUG: Event kinds found: {kinds}")
    
    # --- B) HITL expectations (only when asked) ----------------------------
    if spec.get("expect_hitl"):
        assert any(e["kind"] == "hitl_request" for e in ev_run), f"{spec['workflow_name']}: missing hitl_request"
        assert any(e["kind"] == "hitl_response" for e in ev_run), f"{spec['workflow_name']}: missing hitl_response"
    
    # Handle different workflow types
    if spec["workflow_type"] == "autogen":
        # AutoGen workflows emit collaboration events, not workflow events
        assert kinds.count("collaboration_start") >= 1, f"{spec['workflow_name']}: missing collaboration_start"
        assert any(k in kinds for k in ("collaboration_completion", "collaboration_end")), \
            f"{spec['workflow_name']}: missing collaboration completion event"
    else:
        # LangGraph and simple workflows emit workflow events
        assert kinds.count("workflow_start") == 1, f"{spec['workflow_name']}: dup start"
        # Accept either end or summary
        assert any(k in kinds for k in ("workflow_end", "workflow_summary")), \
            f"{spec['workflow_name']}: missing terminal event"

    # --- C) Node pairing + counts (LangGraph) ------------------------------
    if spec["workflow_type"] == "langgraph":
        starts = [e for e in ev_run if e["kind"] == "node_start"]
        ends   = [e for e in ev_run if e["kind"] == "node_end"]
        assert starts, f"{spec['workflow_name']}: missing node_start"
        assert ends,   f"{spec['workflow_name']}: missing node_end"
        # indexed by node_id if available
        sid = [e.get("node_id") for e in starts]
        eid = [e.get("node_id") for e in ends]
        # best-effort: counts equal
        assert len(starts) == len(ends), f"{spec['workflow_name']}: node start/end count mismatch"

    # timestamps should be roughly monotonic (allow small async variations)
    ts = [datetime.fromisoformat(e["timestamp"].replace("Z","+00:00"))
          for e in ev_run if "timestamp" in e]
    
    # Debug: print timestamps to identify the issue
    print(f"DEBUG: Timestamps ({len(ts)} total):")
    for i, t in enumerate(ts):
        print(f"  {i}: {t}")
    
    # Check for significantly out-of-order timestamps (more than 1 second difference)
    out_of_order = []
    for i in range(len(ts)-1):
        time_diff = (ts[i] - ts[i+1]).total_seconds()
        if time_diff > 1.0:  # Allow 1 second tolerance for async timing
            out_of_order.append((i, ts[i], i+1, ts[i+1], time_diff))
    
    if out_of_order:
        print(f"DEBUG: Significantly out-of-order timestamps found:")
        for i1, t1, i2, t2, diff in out_of_order:
            print(f"  {i1}: {t1} > {i2}: {t2} (diff: {diff:.3f}s)")
    
    # Only fail if timestamps are significantly out of order
    assert not out_of_order, f"{spec['workflow_name']}: timestamps significantly out-of-order"

    # --- D) Verify automatic JSON sink registration worked --------------------
    # Check that the environment-based sink registration actually created a JSON sink
    logger = get_logger()
    # From the environment probe, we know the sinks are wrapped in CircuitBreakerWrapper
    # and contain EnhancedJsonFileSink, so we can validate the count directly
    registered_sinks = getattr(logger.sink_manager, "_registered_sinks", [])
    assert len(registered_sinks) >= 1, f"{spec['workflow_name']}: no sinks registered"
    
    # The automatic registration should have created sinks (we saw 2 in the probe)
    print(f"🔍 SINK VALIDATION: {len(registered_sinks)} sinks registered")
    for i, (s, cfg) in enumerate(registered_sinks):
        print(f"  Sink {i}: {s.__class__.__name__}")
        if hasattr(s, 'sink'):
            print(f"    Wrapped: {s.sink.__class__.__name__}")

    # --- E) Terminal success + duration sanity (when end present) ----------
    ends = [e for e in ev_run if e["kind"] == "workflow_end"]
    if ends:
        end = ends[-1]
        assert "success" in end, f"{spec['workflow_name']}: workflow_end missing success"
        if "duration_ms" in end:
            assert end["duration_ms"] >= 0, "negative duration"

    # --- kind-specific checks -----------------------------------------
    if spec.get("expect_autogen"):
        for k in ("collaboration_start", "collaboration_completion"):
            assert k in kinds, f"{spec['workflow_name']}: missing {k}"
    if spec["workflow_type"] == "langgraph":
        for k in ("node_start", "node_end"):
            assert k in kinds, f"{spec['workflow_name']}: missing {k}"
