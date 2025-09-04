# tests/integration/test_event_kinds_inventory.py
import asyncio, json, collections
import pytest
from unittest.mock import patch
from core.tools.logging.core.manager import init_logging, get_logger

class MemorySink:
    def __init__(self): self.events = []
    def handle(self, ev): self.events.append(ev)  # SinkManager calls handle()
    def write(self, ev): self.events.append(ev)
    def close(self): pass

@pytest.mark.asyncio
async def test_inventory_real_workflow_event_kinds(monkeypatch):
    monkeypatch.setenv("LOG_FILE", "false")
    monkeypatch.setenv("LOG_CONSOLE", "false")

    init_logging()
    logger = get_logger()
    mem = MemorySink()
    logger.sink_manager.register_sink(mem)

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    # Avoid interactive HITL
    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal":"inventory"})

    kinds = [e.get("kind") or e.get("type") for e in mem.events]
    ctr = collections.Counter(kinds)
    print("EVENT COUNTS:", json.dumps(ctr, indent=2, sort_keys=True))

    # sanity
    assert "workflow_start" in ctr
    assert ctr["workflow_start"] == 1
