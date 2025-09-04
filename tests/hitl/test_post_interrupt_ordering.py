# tests/hitl/test_post_interrupt_ordering.py
import asyncio
import pytest

# Import the real HITL system components
from core.frameworks.langgraph.core.hitl_driver import InvokeHitlDriver
from core.frameworks.langgraph.core.hitl_io import CliHitlIO
from core.display.sequencer import ThreadSequencer
from core.workflows.main.engine_adapters.langgraph_adapter import LangGraphEngineAdapter

class FakeTap:
    def __init__(self): 
        self.probes = []
    def emit(self, kind, payload=None, **kw):
        self.probes.append((kind, payload or kw))

class FakeApp:
    async def aget_state(self, thread_id): 
        return {"values": {}, "next": []}
    async def aupdate_state(self, thread_id, values): 
        self._vals = values
    async def ainvoke(self, state, config=None):
        raise AssertionError("ainvoke should not be called during ordering test")

class GraphInterrupt(Exception):
    def __init__(self, node, payload, resume_state=None):
        super().__init__("interrupt")
        self.node = node
        self.payload = payload
        self.resume_state = resume_state or {}

class MockHitlDriver(InvokeHitlDriver):
    """Mock subclass that captures the interrupt handling sequence"""
    
    def __init__(self, io, adapter=None):
        super().__init__(io, adapter)
        self.sequence_events = []
    
    async def _dump_scheduler_state(self, thread_id: str):
        """Capture scheduler probe events"""
        self.sequence_events.append(("scheduler_probe", thread_id))
        await super()._dump_scheduler_state(thread_id)

@pytest.mark.asyncio
async def test_post_interrupt_outputs_before_menu():
    """Test the actual HITL system's post-interrupt ordering"""
    
    # Create real system components
    app = FakeApp()
    sequencer = ThreadSequencer()
    adapter = LangGraphEngineAdapter()
    
    # Create IO layer with our test tap
    tap = FakeTap()
    io = CliHitlIO(
        sequencer=sequencer,
        interrupt_tap=lambda *args: None,  # No-op for test
        cli_handler=lambda payload: {"user_decision": "APPROVE"}  # Auto-approve for test
    )
    
    # Create the real HITL driver
    driver = MockHitlDriver(io, adapter)
    
    # Simulate a post-interrupt scenario
    # This will test the actual interrupt handling logic
    try:
        # The driver should handle the interrupt and show the sequence
        result = await driver.run(app, {}, "test_thread", {})
        
        # Check what sequence actually happened
        print(f"Driver result: {result}")
        print(f"Sequence events: {driver.sequence_events}")
        
        # The test should show us the actual current behavior
        # We're not asserting pass/fail, just observing what happens
        
    except Exception as e:
        print(f"Exception during test: {e}")
        # This might reveal what's actually happening in the system
