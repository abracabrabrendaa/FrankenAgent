# tests/debug/test_same_logger_double_registration_no_dup.py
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
async def test_same_logger_double_registration_dedupes(tmp_path, monkeypatch):
    p = tmp_path / "events.jsonl"
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(p))
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()
    # Register same path twice on same logger
    JsonFileSinkPlugin.register(logger, {"path": str(p)})
    JsonFileSinkPlugin.register(logger, {"path": str(p)})

    runner = SimpleWorkflowRunner(display_mode="silent")
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"})

    sm = getattr(logger, "sink_manager", None)
    if sm and hasattr(sm, "sinks"):
        for s in list(sm.sinks):
            close = getattr(s, "close", None)
            if callable(close):
                close()

    ev = _read_events(p)
    starts = [e for e in ev if e.get("kind") == "workflow_start"]
    assert len(starts) == 1, f"Double-registration on same logger should not duplicate, got {len(starts)}"
