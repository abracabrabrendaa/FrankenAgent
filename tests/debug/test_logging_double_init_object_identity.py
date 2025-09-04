# tests/debug/test_logging_double_init_object_identity.py
import os, asyncio, json
from pathlib import Path
from unittest.mock import patch
import pytest

from core.tools.logging.core.manager import init_logging, get_logger
from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin
from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner

def _read_events(p: Path):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip().startswith("{")]

@pytest.mark.asyncio
async def test_two_logger_instances_cause_duplicate_start(tmp_path, monkeypatch):
    p = tmp_path / "events.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(p))
    monkeypatch.setenv("LOG_CONSOLE", "false")

    # First init + logger A
    init_logging()
    logger_a = get_logger()
    JsonFileSinkPlugin.register(logger_a, {"path": str(p)})

    # Constructing the runner (or inside it) calls init_logging AGAIN → logger B
    runner = SimpleWorkflowRunner(display_mode="silent")
    logger_b = get_logger()

    # Sanity: different objects or different ids
    assert logger_a is not logger_b or id(logger_a) != id(logger_b)

    # Run once (HITL path to mirror your failing test)
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"})

    # Close any sinks
    for lg in (logger_a, logger_b):
        sm = getattr(lg, "sink_manager", None)
        if sm and hasattr(sm, "sinks"):
            for s in list(sm.sinks):
                close = getattr(s, "close", None)
                if callable(close):
                    close()

    ev = _read_events(p)
    starts = [e for e in ev if e.get("kind") == "workflow_start"]
    assert len(starts) == 2, f"Expected 2 workflow_start, got {len(starts)}"
