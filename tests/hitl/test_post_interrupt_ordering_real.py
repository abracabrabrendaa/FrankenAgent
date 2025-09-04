# tests/hitl/test_post_interrupt_ordering_real.py
import asyncio
import pytest
from uuid import uuid4

from core.frameworks.langgraph.core.hitl_driver import InvokeHitlDriver
from core.frameworks.langgraph.core.hitl_io import CliHitlIO
from core.display.sequencer import ThreadSequencer
from core.workflows.main.engine_adapters.langgraph_adapter import LangGraphEngineAdapter

# Use your real GraphInterrupt if available; otherwise fallback shim for the test
try:
    from langgraph.errors import GraphInterrupt
    from langgraph.types import Interrupt
except Exception:
    class Interrupt:
        def __init__(self, value, id="placeholder-id"):
            self.value = value
            self.id = id
    
    class GraphInterrupt(Exception):
        def __init__(self, interrupts=()):
            super().__init__("interrupt")
            self.interrupts = interrupts
            # For compatibility with the driver code that accesses .value
            if interrupts:
                self.value = interrupts[0]
            else:
                self.value = None

class CapturingSequencer(ThreadSequencer):
    """Real sequencer behavior + capture of render order."""
    def __init__(self):
        super().__init__()
        self.events = []

    def enqueue(self, execution_id: str, event: dict, renderer, ordered: bool) -> bool:
        """Capture all events that go through the sequencer."""
        if event.get("type") == "agent_output":
            self.events.append(("node_output", event.get("node_name"), event.get("output"), event.get("config")))
        return super().enqueue(execution_id, event, renderer, ordered)

    def enqueue_barrier(self, execution_id: str):
        """Capture barrier events."""
        self.events.append(("barrier", execution_id))
        return super().enqueue_barrier(execution_id)

class InterruptingApp:
    """
    Realistic app stub that matches the real LangGraph interface:
    - First ainvoke raises a post-interrupt with artifact
    - Second ainvoke would continue the graph (should be reached only on APPROVE)
    """
    def __init__(self):
        self.invokes = 0
        self._state = {"values": {}, "next": []}

    async def aget_state(self, config=None):
        """Exact signature match for real LangGraph - thread_id comes via config."""
        return self._state

    async def aupdate_state(self, values, config=None):
        """Exact signature match for real LangGraph - thread_id comes via config."""
        if values:
            self._state["values"].update(values)

    async def ainvoke(self, state, config=None):
        self.invokes += 1
        if self.invokes == 1:
            # Raise a POST interrupt with artifact
            interrupt = Interrupt(
                value={"mode": "post", "artifact": {"key": "output", "content": {"reply": "ok"}}}
            )
            raise GraphInterrupt([interrupt])
        # Second call would be the normal continuation after APPROVE
        return {"continued": True}

@pytest.mark.asyncio
async def test_post_interrupt_outputs_before_menu_real():
    app = InterruptingApp()
    seq = CapturingSequencer()
    adapter = LangGraphEngineAdapter()  # Constructor takes no args
    # Auto-approve to force the "continue" path
    io = CliHitlIO(
        sequencer=seq,
        interrupt_tap=lambda *args, **kw: None,
        cli_handler=lambda payload: {"user_decision": "APPROVE"},
    )
    driver = InvokeHitlDriver(io, adapter)

    result = await driver.run(app, initial_inputs={}, thread_id="t1", cfg={})

    # 1) Verify ordering: node_output must be recorded before the barrier/menu phase
    kinds = [e[0] for e in seq.events]
    assert kinds, "No sequencer events captured"
    assert kinds[0] == "node_output", f"Expected node_output first, got {kinds}"
    assert "barrier" in kinds, "Expected a UI barrier after output"
    assert kinds.index("node_output") < kinds.index("barrier"), (
        f"Output must precede barrier/menu, got sequence={kinds}"
    )

    # 2) Verify that workflow continued only once after APPROVE
    assert app.invokes == 2, f"Expected exactly two ainvoke calls (interrupt + continue), got {app.invokes}"

    # 3) Adapter meta exists and is coherent (gen bumped on interrupt)
    meta = await adapter._get_meta("t1")
    assert "__gen__" in meta and meta["__gen__"] >= 1, f"Generation not bumped: {meta}"
    assert meta.get("__paused__") is False, "Adapter should be resumed after APPROVE"
