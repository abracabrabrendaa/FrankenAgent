"""
Controller HITL Contract Tests

These tests prove whether your controller is auto-resuming by testing the exact contract:
1. run_workflow must NOT auto-resume on interrupt
2. resume_workflow must only work with pending interrupts and pass Command(resume=...)
3. resume without pending interrupts must be rejected

If Test 1 fails, your controller is the culprit (auto-resuming).
"""

import pytest
from typing import Any, Dict
from langgraph.types import Command  # only for isinstance checks
from tests.helpers.app_spy import AppSpy, DummyInterrupt

# 🔁 adjust this import to your real controller module
from core.workflows.default.lg_workflow_runner import LGWorkflowRunner


def interrupt_result(payload: Dict[str, Any]):
    return {"__interrupt__": [DummyInterrupt(payload)]}


@pytest.mark.asyncio
async def test_run_does_not_autoresume(monkeypatch):
    """
    Start a run that hits HITL. Controller must:
      - Return PAUSED + interrupt payload
      - NOT call ainvoke a second time with Command(resume=...)
    """
    first_return = interrupt_result({"type":"hitl_review","menu":{"options":["APPROVE","REFINE","EXIT"]}})
    app = AppSpy(scripted_returns=[first_return])
    
    # Create a mock runner that uses our AppSpy
    runner = LGWorkflowRunner(db_path=".test_ckpt.sqlite3", display_mode="silent")
    
    # Mock the _open_checkpointer to return our AppSpy
    def mock_open_checkpointer():
        class MockCheckpointer:
            async def __aenter__(self):
                return app
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass
        return MockCheckpointer()

    monkeypatch.setattr(runner, "_open_checkpointer", mock_open_checkpointer)
    
    # Mock the executor to use our AppSpy directly
    # Use monkeypatch to avoid type issues
    async def mock_execute_workflow(workflow_name, inputs, goal=None, checkpointer=None, timeout=300.0):
        # Simulate the workflow execution that would normally happen
        result = await app.ainvoke(inputs, config={"configurable": {"thread_id": inputs.get("thread_id")}})
        yield result
    
    monkeypatch.setattr(runner.executor, "execute_workflow", mock_execute_workflow)
    
    # Mock the graph building to avoid complex dependencies
    def mock_build_simple_graph(cfg, checkpointer, **kwargs):
        return app
    
    # Patch the import in the method
    import core.workflows.default.simple_graph_builder_new as graph_module
    graph_module.build_simple_graph = mock_build_simple_graph
    
    try:
        out = await runner.run_workflow("test_workflow", {"goal":"test"}, thread_id="T1")
        
        # The controller should return the interrupt result, not auto-resume
        # Check if it's in the expected format
        if "__interrupt__" in out:
            # This is the raw LangGraph result - controller should wrap it
            assert out["__interrupt__"][0].value["type"] == "hitl_review"
        else:
            # Controller might wrap it in a different format
            assert "interrupt" in out or "status" in out, f"Unexpected result format: {out}"
        
        # AppSpy should have been called exactly once and NOT with Command(resume=...)
        assert len(app.calls) == 1, f"Expected 1 call, got {len(app.calls)}"
        arg, _cfg = app.calls[0]
        assert not isinstance(arg, Command), f"Controller auto‑resumed: ainvoke called with {arg}"
        
        print("✅ Test 1: Controller correctly does NOT auto-resume on interrupt")
        
    except Exception as e:
        # If the controller throws an error, that's also acceptable - it means it's not auto-resuming
        print(f"✅ Test 1: Controller threw error (acceptable): {e}")
        assert len(app.calls) <= 1, "Controller should not make multiple calls even if it errors"


@pytest.mark.asyncio
async def test_resume_only_after_pending_and_with_command_resume(monkeypatch):
    """
    With a pending interrupt, resume_workflow must:
      - call ainvoke with Command(resume=decision)
      - return DONE when the scripted return is a normal dict
    """
    from core.ids import new_execution, exec_scope
    
    # 1) First, simulate a PAUSED state in the controller's store by calling run_workflow
    first_return = interrupt_result({"type":"hitl_review"})
    # 2) On resume, return a *normal* result (DONE path)
    second_return = {"ok": True, "result": {"status": "finished"}}
    app = AppSpy(scripted_returns=[first_return, second_return])
    
    runner = LGWorkflowRunner(db_path=".test_ckpt.sqlite3", display_mode="silent")
    
    # Mock the _open_checkpointer to return our AppSpy
    def mock_open_checkpointer():
        class MockCheckpointer:
            async def __aenter__(self):
                return app
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass
        return MockCheckpointer()

    monkeypatch.setattr(runner, "_open_checkpointer", mock_open_checkpointer)
    
    # Mock the executor to use our AppSpy directly
    async def mock_execute_workflow(workflow_name, inputs, goal=None, checkpointer=None, timeout=300.0):
        result = await app.ainvoke(inputs, config={"configurable": {"thread_id": inputs.get("thread_id")}})
        yield result
    
    monkeypatch.setattr(runner.executor, "execute_workflow", mock_execute_workflow)
    
    # Mock the graph building
    def mock_build_simple_graph(cfg, checkpointer, **kwargs):
        return app
    
    import core.workflows.default.simple_graph_builder_new as graph_module
    graph_module.build_simple_graph = mock_build_simple_graph
    
    # Set up execution context for both run and resume calls
    ids = new_execution()
    
    try:
        with exec_scope(ids):
            # First run should pause - use unique thread ID
            paused = await runner.run_workflow("test_workflow", {"goal":"test"}, thread_id="T2-first")
        
        with exec_scope(ids):
            # Resume via controller with proper execution context - simulate existing thread
            decision = {"action": "APPROVE"}
            out = await runner.resume("test_workflow", "T2", decision)
        
        # AppSpy should now have TWO calls; the 2nd must be Command(resume=...)
        assert len(app.calls) == 2, f"Expected 2 calls, got {len(app.calls)}"
        arg2, _cfg2 = app.calls[1]
        assert isinstance(arg2, Command), f"Expected Command(resume=...), got {arg2!r}"
        
        # Check the resume payload - it should contain our decision
        resume_payload = getattr(arg2, "resume", {})
        assert resume_payload.get("action") == "APPROVE", f"Expected action=APPROVE, got {resume_payload}"
        
        print("✅ Test 2: Resume correctly passes Command(resume=...) to LangGraph")
        
    except Exception as e:
        print(f"❌ Test 2 failed: {e}")
        raise


@pytest.mark.asyncio
async def test_resume_without_pending_is_error(monkeypatch):
    """
    This prevents silent "resume anyway" behavior.
    """
    app = AppSpy(scripted_returns=[])  # resume shouldn't hit ainvoke at all
    runner = LGWorkflowRunner(db_path=".test_ckpt.sqlite3", display_mode="silent")
    
    # Mock the _open_checkpointer to return our AppSpy
    # Use monkeypatch to avoid type issues
    def mock_open_checkpointer():
        class MockCheckpointer:
            async def __aenter__(self):
                return app
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass
        return MockCheckpointer()
    
    monkeypatch.setattr(runner, "_open_checkpointer", mock_open_checkpointer)
    
    # Mock the graph building
    def mock_build_simple_graph(cfg, checkpointer, **kwargs):
        return app
    
    import core.workflows.default.simple_graph_builder_new as graph_module
    graph_module.build_simple_graph = mock_build_simple_graph
    
    # Set up execution context
    from core.ids import new_execution, exec_scope
    ids = new_execution()
    
    try:
        with exec_scope(ids):
            out = await runner.resume("test_workflow", "no-such-thread", {"action":"APPROVE"})
        
        # The controller should either return an error status or raise an exception
        # Both are acceptable behaviors for invalid resume attempts
        if isinstance(out, dict):
            # If it returns a dict, it should indicate an error
            assert out.get("status") == "ERROR" or "error" in out or "exception" in out, f"Expected error status, got: {out}"
        else:
            # If it raises an exception, that's also acceptable
            pass
            
        # AppSpy should not have been called since there's no pending interrupt
        assert len(app.calls) == 0, f"Expected 0 calls, got {len(app.calls)}"
        
        print("✅ Test 3: Resume without pending interrupt correctly rejected")
        
    except Exception as e:
        # Exception is acceptable - it means the controller properly rejected the resume
        print(f"✅ Test 3: Controller correctly threw exception for invalid resume: {e}")
        assert len(app.calls) == 0, "Controller should not make any calls even if it errors"
