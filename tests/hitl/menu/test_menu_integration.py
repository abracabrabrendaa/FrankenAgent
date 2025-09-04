import asyncio

from langgraph.graph import StateGraph, END
import pytest
from typing import TypedDict

from core.tools.hitl import with_hitl


# Simple state schema for the test
class TestState(TypedDict, total=False):
    output: str
    user_decision: str


@pytest.mark.asyncio
async def test_menu_options_survive_through_graph(monkeypatch):
    """Build a minimal LangGraph pipeline and ensure wrapper still preserves menu options."""

    # --- Arrange ---------------------------------------------------------
    menu_cfg = {"options": ["APPROVE", "EXIT"]}

    node_cfg = {
        "name": "coder",
        "node_type": "agent",
        "hitl": {"enabled": True, "mode": "post", "menu_config": menu_cfg},
        "outputs": ["user_decision"],
        "config": {},
    }

    async def base_fn(state, *_, **__):
        # Return something so post-mode executes
        return {"output": "hello world"}

    captured_payload = {}

    def fake_interrupt(payload):
        nonlocal captured_payload
        captured_payload = payload
        return {"user_decision": "APPROVE"}

    monkeypatch.setattr(
        "core.tools.hitl.utils.get_langgraph_interrupt", lambda: fake_interrupt
    )

    wrapped_node = with_hitl(node_cfg["name"], node_cfg, base_fn)

    # Use the TypedDict state schema
    sg = StateGraph(TestState)
    sg.add_node("coder", wrapped_node)
    sg.set_entry_point("coder")
    sg.add_edge("coder", END)

    graph = sg.compile()

    # --- Act -------------------------------------------------------------
    # Await async invoke because wrapped node is async
    result = await graph.ainvoke({})

    # --- Assert ----------------------------------------------------------
    assert captured_payload.get("menu", {}).get("options") == [
        "APPROVE",
        "EXIT",
    ], "Menu options lost within graph execution"

    print("✅ Graph-level execution preserved menu options")
