import os
import json
import pytest
from unittest.mock import patch

from core.tools.logging.core.manager import init_logging, get_logger
from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin
from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner


def _read_events(path: str):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip().startswith("{")]


@pytest.mark.asyncio
async def test_json_sink_double_registration_behavior(tmp_path, monkeypatch):
    # Arrange first run: environment points to p1
    p1 = tmp_path / "events1.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(p1))
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()  # triggers auto plugin registration (jsonfile → p1)

    # Manual registration to the SAME path (dedupe check looks at logger.sinks, not sink_manager)
    JsonFileSinkPlugin.register(logger, {"path": str(p1)})

    runner = SimpleWorkflowRunner(display_mode="silent")

    # Act 1: run HITL mock; expect duplicate workflow_start events for p1
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"})

    # Flush/close sinks
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        for sink in list(sink_manager.sinks):
            close = getattr(sink, "close", None)
            if callable(close):
                close()

    ev1 = _read_events(str(p1))
    starts1 = [e for e in ev1 if e.get("kind") == "workflow_start"]
    assert len(starts1) == 2, f"Expected 2 workflow_start in first file, got {len(starts1)}"

    # Arrange second run: register a sink to a NEW path p2 (old sinks still point at p1)
    p2 = tmp_path / "events2.jsonl"
    JsonFileSinkPlugin.register(logger, {"path": str(p2)})

    # Act 2: run again; p2 should get a single start
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "y"})

    # Flush/close sinks
    if sink_manager and hasattr(sink_manager, "sinks"):
        for sink in list(sink_manager.sinks):
            close = getattr(sink, "close", None)
            if callable(close):
                close()

    ev2 = _read_events(str(p2))
    starts2 = [e for e in ev2 if e.get("kind") == "workflow_start"]
    assert len(starts2) == 1, f"Expected 1 workflow_start in second file, got {len(starts2)}"


