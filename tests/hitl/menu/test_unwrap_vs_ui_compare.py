import pytest
from typing import Dict, Any, TypedDict

from core.tools.hitl import with_hitl
from core.workflows.utils.hitl_cli_driver import run_with_hitl
from core.workflows.utils import hitl_cli_driver as driver_mod
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver


class TestState(TypedDict, total=False):
    output: str
    user_decision: str


@pytest.mark.asyncio
async def test_unwrap_payload_has_options_but_ui_receives_none(monkeypatch):
    # Capture both driver-unwrapped payload and final UI payload
    seen_unwrapped: Dict[str, Any] = {}
    seen_ui: Dict[str, Any] = {}

    # Spy _unwrap_interrupt_payload to record what driver extracts
    orig_unwrap = driver_mod._unwrap_interrupt_payload

    def spy_unwrap(x: Any, *args, **kwargs):  # type: ignore[name-defined]
        nonlocal seen_unwrapped
        out = orig_unwrap(x, *args, **kwargs)
        seen_unwrapped = dict(out) if isinstance(out, dict) else {}
        return out

    monkeypatch.setattr(driver_mod, "_unwrap_interrupt_payload", spy_unwrap)

    # Spy UI to record what UI actually receives
    import core.frameworks.langgraph.core.hitl_ui as ui

    def spy_ui(payload: Dict[str, Any]) -> Dict[str, Any]:
        nonlocal seen_ui
        seen_ui = dict(payload)
        return {"user_decision": "EXIT", "agent_feedback": "test"}

    monkeypatch.setattr(ui, "handle_interrupt_cli", spy_ui)

    # Minimal app with checkpointer to exercise resume path
    async def base_fn(state, *_a, **_k):
        return {"output": "hello"}

    node_cfg = {
        "name": "coder",
        "node_type": "agent",
        "hitl": {
            "enabled": True,
            "mode": "post",
            "menu_config": {"options": ["APPROVE", "EXIT"]},
        },
        "outputs": ["user_decision"],
        "config": {},
    }

    wrapped = with_hitl(node_cfg["name"], node_cfg, base_fn)
    sg = StateGraph(TestState)
    sg.add_node("coder", wrapped)
    sg.set_entry_point("coder")
    sg.add_edge("coder", END)
    app = sg.compile(checkpointer=MemorySaver())

    await run_with_hitl(app, initial_inputs={}, thread_id="t")

    # Driver sees unwrapped payload (after LG handoff)
    assert seen_unwrapped != {}, "Driver did not unwrap payload"

    # If cause is LG resume pruning, 'options' are absent already in unwrapped payload
    assert seen_unwrapped.get("options") in (None, []), seen_unwrapped
    # UI also sees missing options
    assert seen_ui.get("options") in (None, []), seen_ui

