# tests/hitl/test_exit_no_rerun_real.py
import pytest
from core.frameworks.langgraph.core.hitl_driver import InvokeHitlDriver
from core.frameworks.langgraph.core.hitl_io import CliHitlIO
from core.display.sequencer import ThreadSequencer
from core.workflows.main.engine_adapters.langgraph_adapter import LangGraphEngineAdapter

try:
    from langgraph.errors import GraphInterrupt  # use the real one if available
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

class ExitInterruptingApp:
    """
    First ainvoke raises post-interrupt.
    On proper EXIT handling, driver must halt and not call ainvoke again.
    """
    def __init__(self):
        self.invokes = 0
        self._state = {"values": {}, "next": []}

    async def ainvoke(self, state, config=None):
        self.invokes += 1
        if self.invokes == 1:
            # Simulate post-interrupt from 'coder' with finished artifact
            from langgraph.types import Interrupt
            interrupt = Interrupt(
                value={"mode": "post", "artifact": {"key": "output", "content": {"reply": "ok"}}}
            )
            raise GraphInterrupt([interrupt])
        # If the driver incorrectly re-invokes on EXIT, we would hit here.
        return {"continued": True}

    # Mock graph interface methods that the adapter expects
    async def aget_state(self, config=None):
        return self._state

    async def aupdate_state(self, config=None, values=None):
        if values:
            self._state["values"].update(values)

@pytest.mark.asyncio
async def test_exit_halts_and_never_reinvokes_real():
    """
    Test that EXIT decision properly halts the workflow and never re-invokes.
    The driver already has this implemented - this test should pass.
    """
    app = ExitInterruptingApp()
    seq = ThreadSequencer()
    adapter = LangGraphEngineAdapter()  # Constructor takes no args
    io = CliHitlIO(
        sequencer=seq,
        interrupt_tap=lambda *args, **kw: None,
        cli_handler=lambda payload: {"user_decision": "EXIT"},
    )
    driver = InvokeHitlDriver(io, adapter)

    # The driver should catch the GraphInterrupt, handle EXIT, and return halted status
    result = await driver.run(app, initial_inputs={}, thread_id="t2", cfg={})
    
    # 1) Driver should report a halted/exit-like outcome
    assert isinstance(result, dict), f"Unexpected result shape: {result}"
    assert result.get("status") == "halted", f"Expected halted status, got {result}"
    assert result.get("reason") == "EXIT", f"Expected EXIT reason, got {result}"

    # 2) Ainvoke must NOT be called a second time (only initial call that raised interrupt)
    assert app.invokes == 1, f"ainvoke called {app.invokes} times; must be exactly 1 on EXIT"

    # 3) Checkpoint must carry durable halted flag
    meta = await adapter._get_meta("t2")
    assert meta.get("__halted__") is True, f"__halted__ should be True after EXIT, got {meta}"
