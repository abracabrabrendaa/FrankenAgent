# tests/integration/test_find_agent_payloads.py
import asyncio, json
import pytest
from unittest.mock import patch
from core.tools.logging.core.manager import init_logging, get_logger

class MemorySink:
    def __init__(self): self.events=[]
    def handle(self, ev): self.events.append(ev)  # SinkManager calls handle()
    def write(self, ev): self.events.append(ev)
    def close(self): pass

@pytest.mark.asyncio
async def test_locate_agent_payloads(monkeypatch):
    monkeypatch.setenv("LOG_FILE", "false")
    monkeypatch.setenv("LOG_CONSOLE", "false")
    init_logging()
    logger = get_logger()
    mem = MemorySink()
    logger.sink_manager.register_sink(mem)

    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    with patch('builtins.input', return_value="2"):
        await runner.run_workflow("agent_creation_with_hitl_mock", {"goal":"locate"})

    def pick(keys):  # helper to find payloads that look interesting
        return [
            e for e in mem.events
            if any(k in e for k in keys)
        ]
    interesting = pick([
        "agent_name","model","tokens_prompt","tokens_completion","cost_estimate","duration_ms","qa_analysis"
    ])
    print("SUSPECT EVENTS:", json.dumps(interesting, indent=2, default=str)[:5000])

    assert len(interesting) > 0, "No events with agent-like payloads found"
