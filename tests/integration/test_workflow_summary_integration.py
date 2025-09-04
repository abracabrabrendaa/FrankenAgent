#!/usr/bin/env python3
"""
Integration test: Workflow summary integration
"""

import pytest
from unittest.mock import patch

from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import get_logger, init_logging
from tests.helpers.memory_sink import MemorySink
from core.tools.logging.sinks.summary_sink import SummarySink

def flush_sinks():
    """Helper function to flush all sinks for immediate determinism in tests"""
    from core.tools.logging.core.manager import get_logger
    logger = get_logger()
    if hasattr(logger, "sink_manager") and hasattr(logger.sink_manager, "flush"):
        logger.sink_manager.flush()

@pytest.mark.asyncio
async def test_summary_emitted_for_real_workflow(tmp_path, monkeypatch):
    """
    Run a real workflow end-to-end and assert we see exactly one workflow_summary.
    Uses a MemorySink to avoid filesystem + buffering artifacts.
    """
    # --- logging setup: disable file/console to avoid side effects
    monkeypatch.setenv("LOG_FILE", "false")
    monkeypatch.setenv("LOG_CONSOLE", "false")
    # If you have a toggle to auto-enable SummarySink, set it; otherwise we attach manually.        
    # monkeypatch.setenv("LOG_SUMMARY_SINK", "true")

    init_logging()
    logger = get_logger()

    # --- attach sinks explicitly: MemorySink + SummarySink
    mem = MemorySink()
    # Use the correct register_sink method
    logger.sink_manager.register_sink(mem)         # capture all raw events
    logger.sink_manager.register_sink(SummarySink())  # generate workflow_summary on end

    # --- run an actual workflow (HITL case exercised)
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    # Avoid interactive prompt in HITL; select "Reject" or "Continue" as needed.
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "integration summary test"}, goal="integration summary test")
                                                

    # --- use simple sink flushing pattern
    flush_sinks()

    # --- assertions
    kinds = [e.get("kind") or e.get("type") for e in mem.events]
    assert "workflow_start" in kinds, "no workflow_start captured"
    assert "workflow_end" in kinds or "workflow_summary" in kinds, "no terminal event captured"     

    # There should be exactly one summary
    summaries = [e for e in mem.events if (e.get("kind") or e.get("type")) == "workflow_summary"]   
    assert len(summaries) == 1, f"expected 1 workflow_summary, got {len(summaries)}"

@pytest.mark.asyncio
async def test_summary_written_to_json_file(tmp_path, monkeypatch):
    log_file = tmp_path / "events.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(log_file))
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()
    # Ensure SummarySink exists (attach if not auto)
    logger.sink_manager.register_sink(SummarySink())

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "json summary test"}, goal="json summary test")
                                                

    # use simple sink flushing pattern
    flush_sinks()

    # read file and assert workflow_summary exists exactly once
    rows = [l for l in log_file.read_text(encoding="utf-8").splitlines() if l.strip().startswith("{")]
    summaries = [r for r in rows if "workflow_summary" in r]
    assert len(summaries) == 1, f"expected 1 workflow_summary in file, got {len(summaries)}"

@pytest.mark.asyncio
async def test_debug_json_file_field_names(tmp_path, monkeypatch):
    """Debug test to see exactly what field names are in the JSON file events"""
    log_file = tmp_path / "debug_events.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(log_file))
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()
    # Ensure SummarySink exists (attach if not auto)
    logger.sink_manager.register_sink(SummarySink())

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "debug field test"}, goal="debug field test")
                                                

    # use simple sink flushing pattern
    flush_sinks()

    # read file and analyze field names
    rows = [l for l in log_file.read_text(encoding="utf-8").splitlines() if l.strip().startswith("{")]
    assert len(rows) > 0, "no events written to file"
    
    # Print first few events for debugging
    print(f"DEBUG: Found {len(rows)} events in file")
    for i, row in enumerate(rows[:3]):  # Show first 3 events
        print(f"Event {i}: {row[:200]}...")  # Truncate for readability
