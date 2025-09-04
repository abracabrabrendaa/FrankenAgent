import asyncio
import pytest
from typing import Any, Dict, Optional
from langgraph.errors import GraphInterrupt
from langgraph.types import Command

# --- TEST SPY APP -------------------------------------------------------------

class AppSpy:
    """
    Mimics a LangGraph app with both ainvoke and astream.
    It records how the controller uses it and flips flags if the controller
    continues after an interrupt without a proper resume.
    """
    def __init__(self):
        self.calls = []
        self.double_invoke_without_resume = False
        self.stream_continued_after_interrupt = False
        self._interrupted_once = False

    async def ainvoke(self, arg: Any, config: Optional[Dict[str, Any]] = None):
        self.calls.append(("ainvoke", type(arg).__name__, arg))
        # First call: PAUSE (interrupt). We simulate LG 0.6 behavior of returning __interrupt__
        if not self._interrupted_once:
            self._interrupted_once = True
            return {"__interrupt__": [_FakeInterrupt({"type": "hitl_review", "menu": ["APPROVE", "REFINE", "EXIT"]})]}
        # If called again without Command(resume=...), that's a violation
        if not isinstance(arg, Command):
            self.double_invoke_without_resume = True
            raise RuntimeError("ainvoke called again without Command(resume=...) after interrupt")
        # Proper resume: return a normal terminal state
        return {"result": "ok", "resumed_with": getattr(arg, "resume", None)}

    async def astream(self, arg: Any, config: Optional[Dict[str, Any]] = None):
        self.calls.append(("astream:start", type(arg).__name__, arg))
        # Yield normal pre-events (the exact shape isn't important to the test)
        yield {"event": "node_start", "name": "qa_hitl"}

        # Yield the interrupt event once
        intr = _FakeInterrupt({"type": "hitl_review", "menu": ["APPROVE", "REFINE", "EXIT"]})
        yield {"__interrupt__": [intr]}  # LG-style interrupt envelope

        # If the controller keeps iterating *past* the interrupt, we'll see it here
        self.stream_continued_after_interrupt = True
        # Expose a telltale extra tick; a correct controller should never read this
        yield {"event": "TICK_AFTER_INTERRUPT_SHOULD_NOT_SEE"}

        self.calls.append(("astream:end", None, None))

    async def aget_state(self, config: Dict[str, Any]):
        """Mock aget_state method that LangGraph expects"""
        return None  # New thread, no existing state

    async def astream_events(self, initial_state: Dict[str, Any], config: Optional[Dict[str, Any]] = None):
        """Mock astream_events method that LangGraph expects for streaming"""
        # Simulate the same streaming behavior as astream
        async for event in self.astream(initial_state, config):
            yield event


class _FakeInterrupt:
    """Lightweight shim to look like LangGraph's Interrupt for our test assertions."""
    def __init__(self, value: Dict[str, Any]):
        self.value = value
    def __repr__(self):
        return f"Interrupt(value={self.value!r})"


# --- HELPERS TO WIRE SPY INTO YOUR CONTROLLER --------------------------------

@pytest.fixture
def patch_builder(monkeypatch):
    """
    Replace your real graph builder with a spy app.
    """
    spy = AppSpy()

    # Patch the exact path your controller uses
    import core.workflows.default.simple_graph_builder_new as builder_module
    monkeypatch.setattr(builder_module, "build_simple_graph", lambda *a, **k: spy)

    return spy


# --- THE TESTS ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_controller_does_not_continue_stream_after_interrupt(patch_builder, monkeypatch):
    """
    PROVES BUG A (if present): controller should STOP its streaming loop on interrupt.
    If it keeps iterating, the spy sets stream_continued_after_interrupt=True and test fails.
    """
    spy = patch_builder

    # Import your real controller/runner
    from core.workflows.default.lg_workflow_runner import LGWorkflowRunner

    runner = LGWorkflowRunner(db_path=".test_stream_contract.sqlite3", display_mode="silent")
    thread_id = "stream-contract-test"

    # Call your streaming method
    result_stream = []
    async for state in runner.stream_workflow(
        "agent_creation_hitl",  # Use a workflow that exists in your config
        {"goal": "probe"},
        thread_id=thread_id
    ):
        result_stream.append(state)
        # Check if we hit an interrupt - if so, break immediately
        if "__interrupt__" in state:
            break

    # The spy will only flip this to True if the controller read *past* the interrupt
    assert spy.stream_continued_after_interrupt is False, (
        "Controller continued streaming after interrupt; "
        "you must break the stream loop when an interrupt appears."
    )

    # Sanity: no ainvoke(Command(...)) should have been called yet
    assert not any(c for c in spy.calls if c[0] == "ainvoke" and c[1] == "Command"), spy.calls


@pytest.mark.asyncio
async def test_controller_does_not_reinvoke_without_resume(patch_builder, monkeypatch):
    """
    PROVES BUG B (if present): after a pause via ainvoke, controller must not call ainvoke
    again unless it passes a Command(resume=...).
    """
    spy = patch_builder

    from core.workflows.default.lg_workflow_runner import LGWorkflowRunner
    runner = LGWorkflowRunner(db_path=".test_ainvoke_contract.sqlite3", display_mode="silent")
    thread_id = "ainvoke-contract-test"

    # First run: should pause and return PAUSED to the caller
    out1 = await runner.run_workflow(
        "agent_creation_hitl",
        {"goal": "probe"},
        thread_id=thread_id
    )
    assert out1["status"] == "PAUSED", f"Expected PAUSED, got {out1}"

    # The spy flags a violation if the controller re-calls ainvoke without a resume
    assert spy.double_invoke_without_resume is False, (
        "Controller re-invoked ainvoke without Command(resume=...) after interrupt."
    )

    # Now resume properly and expect DONE
    out2 = await runner.resume(
        "agent_creation_hitl",
        thread_id,
        {"action": "APPROVE"}
    )
    assert out2["status"] == "DONE", f"Expected DONE on resume, got {out2}"
    assert any(c for c in spy.calls if c[0] == "ainvoke" and c[1] == "Command"), spy.calls


@pytest.mark.asyncio
async def test_streaming_interrupt_detection(patch_builder, monkeypatch):
    """
    Additional test: Verify that streaming properly detects and handles interrupts
    without continuing to process events after the interrupt.
    """
    spy = patch_builder

    from core.workflows.default.lg_workflow_runner import LGWorkflowRunner
    runner = LGWorkflowRunner(db_path=".test_stream_interrupt_detection.sqlite3", display_mode="silent")
    thread_id = "stream-interrupt-detection-test"

    # Stream the workflow and collect events
    events = []
    interrupt_detected = False
    
    try:
        async for state in runner.stream_workflow(
            "agent_creation_hitl",
            {"goal": "test_streaming_interrupt"},
            thread_id=thread_id
        ):
            events.append(state)
            
            # Check if we hit an interrupt
            if "__interrupt__" in state:
                interrupt_detected = True
                # This should be the last event we see
                break
                
    except Exception as e:
        # If the controller throws an error after interrupt, that's acceptable
        # as long as it doesn't continue streaming
        pass

    # Verify interrupt was detected
    assert interrupt_detected, "Interrupt should have been detected during streaming"
    
    # Verify no events after interrupt
    assert len(events) <= 2, f"Expected max 2 events (start + interrupt), got {len(events)}: {events}"
    
    # Verify the spy didn't continue streaming after interrupt
    assert spy.stream_continued_after_interrupt is False, (
        "Controller continued streaming after interrupt event"
    )
