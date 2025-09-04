#!/usr/bin/env python3
"""
Integration test: Display ready summary end-to-end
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
async def test_display_ready_summary_end_to_end(monkeypatch):
    monkeypatch.setenv("LOG_FILE", "false")
    monkeypatch.setenv("LOG_CONSOLE", "false")
    init_logging()
    logger = get_logger()
    mem = MemorySink()
    logger.sink_manager.register_sink(mem)
    logger.sink_manager.register_sink(SummarySink())

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "display e2e"})

    # Use simple sink flushing pattern
    flush_sinks()

    summaries = [e for e in mem.events if (e.get("kind") or e.get("type")) == "workflow_summary"]
    assert len(summaries) == 1, "missing summary"
    summary = summaries[0]["summary"]
    for f in ["workflow_name","goal","duration_ms","success","total_agent_runs","total_errors","token_usage","agent_run_summary"]:
        assert f in summary
