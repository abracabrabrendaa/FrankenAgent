#!/usr/bin/env python3
import pytest
from langgraph.types import Command

@pytest.mark.asyncio
async def test_router_approve_clears_and_seals():
    from core.workflows.routers.qa_hitl_router import qa_hitl_router
    cfg = {"max_iterations": 5}
    state = {"user_decision": "APPROVE", "hitl_response": {"x":1}, "iteration_count": 0}
    cmd = await qa_hitl_router(state, cfg)
    assert isinstance(cmd, Command)
    assert cmd.goto == "create_agent_file"
    assert cmd.update is not None
    assert cmd.update.get("user_decision") in (None, "", False)
    assert cmd.update.get("_hitl_completed") is True

