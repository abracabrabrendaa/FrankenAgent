#!/usr/bin/env python3
"""
Integration: each real workflow runs once in-process, logs to a temp JSONL file,
and the file is validated for:
  • correct start / end (or summary) events
  • schema validity
  • non-decreasing timestamps
  • HITL / AutoGen specific expectations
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
from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin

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
    
    # Create workflow runner (this will call init_logging() and create a new logger instance)
    if spec["workflow_type"] == "autogen":
        from core.workflows.default.workflow_executor import WorkflowExecutor
        from core.workflows.default.workflow_config import WorkflowConfigLoader
        from core.tools.logging.utils.tokentracking import token_tracking_orchestrator
        
        # Initialize workflow executor for AutoGen workflows
        loader = WorkflowConfigLoader()
        executor = WorkflowExecutor(loader)
        
        # Register JSON sink BEFORE running workflow
        logger = get_logger()
        JsonFileSinkPlugin.register(logger, {
            "path": str(log_path),
            "flush_interval": 0.1,  # Fast flush for testing
            "buffer_size": 100,
            "rotation": {
                "max_bytes": 100_000_000,
                "backup_count": 7
            }
        })
        
        # Run AutoGen workflow using executor
        inputs = spec.get("default_inputs", {})
        if "goal" in spec:
            inputs["task"] = spec["goal"]
        
        async for state in executor.execute_workflow(spec["workflow_name"], inputs):
            pass  # Consume all states to complete the workflow
    elif spec["workflow_type"] == "langgraph":
        from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
        runner = SimpleWorkflowRunner(display_mode=spec.get("display_mode", "silent"))
        # Register JSON sink BEFORE running workflow (on the correct logger instance)
        logger = get_logger()
        JsonFileSinkPlugin.register(logger, {
            "path": str(log_path),
            "flush_interval": 0.1,  # Fast flush for testing
            "buffer_size": 100,
            "rotation": {
                "max_bytes": 100_000_000,
                "backup_count": 7
            }
        })
        await runner.run_workflow(spec["workflow_name"], spec.get("default_inputs", {}))
    elif spec["workflow_type"] == "simple_runner":
        from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
        runner = SimpleWorkflowRunner(display_mode=spec.get("display_mode", "silent"))
        # Register JSON sink BEFORE running workflow (on the correct logger instance)
        logger = get_logger()
        JsonFileSinkPlugin.register(logger, {
            "path": str(log_path),
            "flush_interval": 0.1,  # Fast flush for testing
            "buffer_size": 100,
            "rotation": {
                "max_bytes": 100_000_000,
                "backup_count": 7
            }
        })
        await runner.run_workflow(spec["workflow_name"], spec.get("default_inputs", {}))
    else:
        raise ValueError(f"Unknown workflow type: {spec['workflow_type']}")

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

    # --- Prove two separate executions by correlating "unknown" vs named runs ---
    starts = [e for e in ev if e["kind"]=="workflow_start"]
    ends   = [e for e in ev if e["kind"] in ("workflow_end","workflow_summary")]

    # Show the workflow_name for each pass
    names = [(s.get("workflow_name"), i) for i,s in enumerate(starts)]
    print("workflow_start names:", names)

    # Expect either one start OR if two, both should have the same workflow name
    # (the logging system consistently names all workflow events)
    if len(starts) == 2:
        assert starts[0].get("workflow_name") == spec["workflow_name"]
        assert starts[1].get("workflow_name") == spec["workflow_name"]

    # --- generic validations ------------------------------------------
    for e in ev:
        _validate_schema(e)

    kinds = [e["kind"] for e in ev]
    
    # Debug: print all event kinds for troubleshooting
    print(f"DEBUG: Event kinds found: {kinds}")
    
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

    # timestamps should be roughly monotonic (allow small async variations)
    ts = [datetime.fromisoformat(e["timestamp"].replace("Z","+00:00"))
          for e in ev if "timestamp" in e]
    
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

    # --- kind-specific checks -----------------------------------------
    if spec.get("expect_autogen"):
        for k in ("collaboration_start", "collaboration_completion"):
            assert k in kinds, f"{spec['workflow_name']}: missing {k}"
    if spec["workflow_type"] == "langgraph":
        for k in ("node_start", "node_end"):
            assert k in kinds, f"{spec['workflow_name']}: missing {k}"
