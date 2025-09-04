import pytest
from typing import TypedDict, Dict, Any

from core.tools.hitl import with_hitl
from core.workflows.utils.hitl_cli_driver import run_with_hitl
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver


class TestState(TypedDict, total=False):
    output: str
    user_decision: str


def _build_app(with_checkpointer: bool):
    async def base_fn(state, *_a, **_k):
        return {"output": "hello"}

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

    wrapped = with_hitl(node_cfg["name"], node_cfg, base_fn)

    sg = StateGraph(TestState)
    sg.add_node("coder", wrapped)
    sg.set_entry_point("coder")
    sg.add_edge("coder", END)
    if with_checkpointer:
        return sg.compile(checkpointer=MemorySaver())
    return sg.compile()


@pytest.mark.asyncio
async def test_checkpointer_is_cause_of_menu_loss(monkeypatch):
    # Spy UI to capture payload seen by UI
    ui_payload_no_ckpt: Dict[str, Any] = {}
    ui_payload_ckpt: Dict[str, Any] = {}

    import core.frameworks.langgraph.core.hitl_ui as ui

    def spy_ui_no_ckpt(payload: Dict[str, Any]) -> Dict[str, Any]:
        nonlocal ui_payload_no_ckpt
        ui_payload_no_ckpt = dict(payload)
        return {"user_decision": "EXIT", "agent_feedback": "test"}

    def spy_ui_ckpt(payload: Dict[str, Any]) -> Dict[str, Any]:
        nonlocal ui_payload_ckpt
        ui_payload_ckpt = dict(payload)
        return {"user_decision": "EXIT", "agent_feedback": "test"}

    # 1) Without checkpointer → expect options preserved to UI
    app_no_ckpt = _build_app(with_checkpointer=False)
    monkeypatch.setattr(ui, "handle_interrupt_cli", spy_ui_no_ckpt)
    with pytest.raises(RuntimeError):  # resume requires checkpointer; first iteration still captures UI
        await run_with_hitl(app_no_ckpt, initial_inputs={}, thread_id="t1")
    assert ui_payload_no_ckpt.get("options") == ["APPROVE", "EXIT"], ui_payload_no_ckpt

    # 2) With checkpointer → expect options missing/defaulted at UI
    app_ckpt = _build_app(with_checkpointer=True)
    monkeypatch.setattr(ui, "handle_interrupt_cli", spy_ui_ckpt)
    await run_with_hitl(app_ckpt, initial_inputs={}, thread_id="t2")
    assert ui_payload_ckpt.get("options") in (None, [], ["APPROVE", "REFINE", "EXIT"]), ui_payload_ckpt

