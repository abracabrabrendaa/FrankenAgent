"""
Test the Reference Controller Implementation

This test verifies that our reference controller implementation correctly passes
all the HITL contract tests. If this passes, it proves our test framework works
and shows the expected behavior.
"""

import pytest
from typing import Any, Dict
from langgraph.types import Command
from tests.helpers.app_spy import AppSpy, DummyInterrupt
from tests.hitl_mri.reference_controller import run_workflow, resume_workflow


def interrupt_result(payload: Dict[str, Any]):
    return {"__interrupt__": [DummyInterrupt(payload)]}


@pytest.mark.asyncio
async def test_reference_run_does_not_autoresume():
    """
    Test that the reference controller correctly does NOT auto-resume
    """
    first_return = interrupt_result({"type":"hitl_review","menu":{"options":["APPROVE","REFINE","EXIT"]}})
    app = AppSpy(scripted_returns=[first_return])

    out = await run_workflow(app, thread_id="T1", inputs={"goal":"test"})
    assert out["status"] == "PAUSED", out
    assert "interrupt" in out and out["interrupt"]["type"] == "hitl_review", out

    # AppSpy should have been called exactly once and NOT with Command(resume=...)
    assert len(app.calls) == 1
    arg, _cfg = app.calls[0]
    assert not isinstance(arg, Command), f"Reference controller auto‑resumed: ainvoke called with {arg}"
    
    print("✅ Reference controller correctly does NOT auto-resume")


@pytest.mark.asyncio
async def test_reference_resume_only_after_pending_and_with_command_resume():
    """
    Test that the reference controller correctly resumes with Command(resume=...)
    """
    # 1) First, simulate a PAUSED state by calling run_workflow
    first_return = interrupt_result({"type":"hitl_review"})
    # 2) On resume, return a *normal* result (DONE path)
    second_return = {"ok": True, "result": {"status": "finished"}}
    app = AppSpy(scripted_returns=[first_return, second_return])

    paused = await run_workflow(app, "T2", {"goal":"test"})
    assert paused["status"] == "PAUSED"

    # Resume via controller
    decision = {"action": "APPROVE"}
    out = await resume_workflow(app, "T2", decision)

    # AppSpy should now have TWO calls; the 2nd must be Command(resume=...)
    assert len(app.calls) == 2
    arg2, _cfg2 = app.calls[1]
    assert isinstance(arg2, Command), f"Expected Command(resume=...), got {arg2!r}"
    
    # Check the resume payload
    resume_payload = getattr(arg2, "resume", {})
    assert resume_payload.get("action") == "APPROVE", f"Expected action=APPROVE, got {resume_payload}"
    assert resume_payload.get("_src") == "HUMAN", f"Expected _src=HUMAN, got {resume_payload}"

    assert out["status"] == "DONE", out
    assert out["result"]["ok"] is True
    
    print("✅ Reference controller correctly resumes with Command(resume=...)")


@pytest.mark.asyncio
async def test_reference_resume_without_pending_is_error():
    """
    Test that the reference controller rejects resume without pending interrupt
    """
    app = AppSpy(scripted_returns=[])  # resume shouldn't hit ainvoke at all
    out = await resume_workflow(app, "no-such-thread", {"action":"APPROVE"})
    
    assert out["status"] == "ERROR"
    assert out["code"] == "NO_PENDING_INTERRUPT"
    assert len(app.calls) == 0
    
    print("✅ Reference controller correctly rejects resume without pending interrupt")


@pytest.mark.asyncio
async def test_reference_workflow_completes_without_interrupt():
    """
    Test that the reference controller handles normal workflow completion
    """
    normal_result = {"ok": True, "result": "workflow completed"}
    app = AppSpy(scripted_returns=[normal_result])

    out = await run_workflow(app, thread_id="T3", inputs={"goal":"test"})
    assert out["status"] == "DONE", out
    assert out["result"] == normal_result, out

    # AppSpy should have been called exactly once
    assert len(app.calls) == 1
    arg, _cfg = app.calls[0]
    assert not isinstance(arg, Command), "Should not have Command for normal completion"
    
    print("✅ Reference controller correctly handles normal workflow completion")
