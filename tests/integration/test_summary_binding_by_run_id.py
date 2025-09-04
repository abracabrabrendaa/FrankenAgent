# tests/integration/test_summary_binding_by_run_id.py
# Only if you use run_id
import asyncio
import pytest
from unittest.mock import patch
from core.tools.logging.core.manager import init_logging, get_logger
from core.tools.logging.sinks.summary_sink import SummarySink

class MemorySink:
    def __init__(self): self.events=[]
    def handle(self, ev): self.events.append(ev)  # SinkManager calls handle()
    def write(self, ev): self.events.append(ev)
    def close(self): pass

@pytest.mark.asyncio
async def test_summary_binding_by_run_id(monkeypatch):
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
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal":"binding test"})

    # assert all agent-like events have same run_id as workflow_start
    run_ids = {e["run_id"] for e in mem.events if (e.get("kind") in ("workflow_start","workflow_end","workflow_summary")) and "run_id" in e}
    agent_run_runids = {e.get("run_id") for e in mem.events if (e.get("kind") in ("agent_run","node_end","agent_output")) and "run_id" in e}
    assert len(run_ids) == 1
    assert agent_run_runids == run_ids, f"agent runs bound to different or missing run_id: {agent_run_runids} vs {run_ids}"
