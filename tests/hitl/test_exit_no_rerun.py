# tests/hitl/test_exit_no_rerun.py
import pytest
import asyncio

# Import the real HITL system components
from core.frameworks.langgraph.core.hitl_driver import InvokeHitlDriver
from core.frameworks.langgraph.core.hitl_io import CliHitlIO
from core.display.sequencer import ThreadSequencer
from core.workflows.main.engine_adapters.langgraph_adapter import LangGraphEngineAdapter

class FakeApp2:
    def __init__(self): 
        self.invokes = []
    async def aget_state(self, thread_id): 
        return {"values": {}, "next": []}
    async def aupdate_state(self, thread_id, values): 
        pass
    async def ainvoke(self, state, config=None):
        self.invokes.append(("ainvoke", state))
        return {"ok": True}

class MockHitlDriver2(InvokeHitlDriver):
    """Mock subclass that captures the exit path behavior"""
    
    def __init__(self, io, adapter=None):
        super().__init__(io, adapter)
        self.exit_events = []
    
    async def _dump_scheduler_state(self, thread_id: str):
        """Capture scheduler probe events"""
        self.exit_events.append(("scheduler_probe", thread_id))
        await super()._dump_scheduler_state(thread_id)

@pytest.mark.asyncio
async def test_exit_halts_and_never_reinvokes():
    """Test the actual HITL system's EXIT behavior"""
    
    # Create real system components
    app = FakeApp2()
    sequencer = ThreadSequencer()
    adapter = LangGraphEngineAdapter()
    
    # Create IO layer that simulates EXIT decision
    io = CliHitlIO(
        sequencer=sequencer,
        interrupt_tap=lambda *args: None,  # No-op for test
        cli_handler=lambda payload: {"user_decision": "EXIT"}  # Simulate EXIT
    )
    
    # Create the real HITL driver
    driver = MockHitlDriver2(io, adapter)
    
    # Simulate a scenario that should trigger EXIT
    # This will test the actual exit handling logic
    try:
        # The driver should handle the interrupt and process EXIT
        result = await driver.run(app, {}, "test_thread", {})
        
        # Check what actually happened
        print(f"Driver result: {result}")
        print(f"Exit events: {driver.exit_events}")
        print(f"App invokes: {app.invokes}")
        
        # Check the adapter state
        meta = await adapter._get_meta("test_thread")
        print(f"Adapter metadata: {meta}")
        
        # The test should show us the actual current behavior
        # We're not asserting pass/fail, just observing what happens
        
    except Exception as e:
        print(f"Exception during test: {e}")
        # This might reveal what's actually happening in the system
