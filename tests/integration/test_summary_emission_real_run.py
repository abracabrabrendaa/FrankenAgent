#!/usr/bin/env python3
"""
Integration test: Summary emitted in real run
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
async def test_summary_emitted_in_real_run(monkeypatch):
    monkeypatch.setenv("LOG_FILE", "false")
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()
    mem = MemorySink()
    logger.sink_manager.register_sink(mem)
    logger.sink_manager.register_sink(SummarySink())   # ensure it's present

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "summary smoke"})        

    # Use simple sink flushing pattern
    flush_sinks()

    kinds = [e.get("kind") or e.get("type") for e in mem.events]
    assert "workflow_start" in kinds
    assert "workflow_end" in kinds or "workflow_summary" in kinds
    assert kinds.count("workflow_summary") == 1, f"kinds={kinds}"
