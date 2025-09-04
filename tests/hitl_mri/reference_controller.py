"""
Reference HITL Controller Implementation

This is a tiny, pure reference implementation that shows the correct HITL behavior:
- run_workflow: starts workflow, stores interrupt if it occurs, returns PAUSED status
- resume_workflow: only works with pending interrupts, passes Command(resume=...) to LangGraph

This is what your controller should behave like to pass the tests.
"""

from typing import Any, Dict, Optional
from langgraph.types import Command

_pending: dict[str, Dict[str, Any]] = {}

def _extract_interrupt(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract interrupt data from LangGraph result"""
    ints = result.get("__interrupt__", [])
    return getattr(ints[0], "value", None) if ints else None

async def run_workflow(app, thread_id: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Start a new workflow. If it hits HITL, store the interrupt and return PAUSED.
    NEVER auto-resume - that's the key point!
    """
    # Call LangGraph with initial inputs
    out = await app.ainvoke(inputs, config={"configurable": {"thread_id": thread_id}})
    
    # Check if we got an interrupt
    intr = _extract_interrupt(out)
    if intr:
        # Store the pending interrupt for this thread
        _pending[thread_id] = {"interrupt": intr}
        # Return PAUSED status - do NOT call app.ainvoke again!
        return {"status": "PAUSED", "thread_id": thread_id, "interrupt": intr}
    
    # No interrupt - workflow completed
    return {"status": "DONE", "thread_id": thread_id, "result": out}

async def resume_workflow(app, thread_id: str, decision: Dict[str, Any]) -> Dict[str, Any]:
    """
    Resume a paused workflow. Only works if there's a pending interrupt.
    Always passes Command(resume=...) to LangGraph.
    """
    # Check if there's a pending interrupt for this thread
    if thread_id not in _pending:
        return {"status": "ERROR", "code": "NO_PENDING_INTERRUPT", "thread_id": thread_id}
    
    # Resume with Command(resume=...) - this is the correct pattern
    out = await app.ainvoke(
        Command(resume={**decision, "_src": "HUMAN"}),
        config={"configurable": {"thread_id": thread_id}},
    )
    
    # Clear the pending interrupt
    _pending.pop(thread_id, None)
    
    # Check if we got another interrupt
    intr = _extract_interrupt(out)
    if intr:
        # Store the new pending interrupt
        _pending[thread_id] = {"interrupt": intr}
        return {"status": "PAUSED", "thread_id": thread_id, "interrupt": intr}
    
    # No more interrupts - workflow completed
    return {"status": "DONE", "thread_id": thread_id, "result": out}
