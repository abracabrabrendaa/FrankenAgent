import asyncio
from typing import TypedDict, Dict, Any

import pytest

from core.tools.hitl import with_hitl
from core.workflows.utils.hitl_cli_driver import run_with_hitl
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver


class TestState(TypedDict, total=False):
    output: str
    user_decision: str


@pytest.mark.asyncio
async def test_runner_prunes_menu_between_wrapper_and_ui(monkeypatch):
    """Smoking gun: prove payload has options at wrapper time but not at UI time."""

    built_payload: Dict[str, Any] = {}
    ui_payload: Dict[str, Any] = {}

    # Spy on payload construction at wrapper time
    import core.tools.hitl.payload as hw
    orig_build = hw.build_hitl_payload

    def spy_build(*args, **kwargs):
        nonlocal built_payload
        p = orig_build(*args, **kwargs)
        built_payload = dict(p)
        return p

    monkeypatch.setattr(hw, "build_hitl_payload", spy_build)

    # Spy on UI to capture payload seen by the CLI, and auto-exit
    import core.frameworks.langgraph.core.hitl_ui as ui

    def spy_ui(payload: Dict[str, Any]) -> Dict[str, Any]:
        nonlocal ui_payload
        ui_payload = dict(payload)
        return {"user_decision": "EXIT", "agent_feedback": "test"}

    monkeypatch.setattr(ui, "handle_interrupt_cli", spy_ui)

    # Build a minimal graph with HITL-post on coder and 2-option menu
    node_cfg = {
        "name": "coder",
        "node_type": "agent",
        "hitl": {
            "enabled": True,
            "mode": "post",
            "menu_config": {
                "options": ["APPROVE", "EXIT"],
                "descriptions": {"APPROVE": "Continue", "EXIT": "Stop"},
            },
        },
        "outputs": ["user_decision"],
        "config": {},
    }

    async def base_fn(state, *_a, **_k):
        return {"output": "hello"}

    wrapped = with_hitl(node_cfg["name"], node_cfg, base_fn)

    sg = StateGraph(TestState)
    sg.add_node("coder", wrapped)
    sg.set_entry_point("coder")
    sg.add_edge("coder", END)
    app = sg.compile(checkpointer=MemorySaver())

    # Run via the HITL driver so GraphInterrupt pause/resume path is exercised
    out = await run_with_hitl(app, initial_inputs={}, thread_id="t1")
    assert isinstance(out, dict)

    # Built payload has options and nested menu
    assert built_payload.get("options") == ["APPROVE", "EXIT"], built_payload
    assert built_payload.get("menu", {}).get("options") == ["APPROVE", "EXIT"], built_payload

    # UI receives payload without options/menu (pruned), or defaults injected by UI fallback
    no_options = ui_payload.get("options") in (None, [])
    defaulted = ui_payload.get("options") == ["APPROVE", "REFINE", "EXIT"]
    assert no_options or defaulted, ui_payload
    assert ui_payload.get("menu") in ({}, None) or ui_payload.get("menu", {}).get("options") in (None, []), ui_payload


