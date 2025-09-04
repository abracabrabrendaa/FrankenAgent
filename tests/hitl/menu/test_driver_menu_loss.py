from core.frameworks.langgraph.core.hitl_ui import _ensure_options
from core.workflows.utils.hitl_cli_driver import _unwrap_interrupt_payload


def test_driver_preserves_menu_options():
    payload = {
        "type": "hitl_review",
        "menu": {"options": ["APPROVE", "EXIT"]},
    }
    fake_interrupt = {"__interrupt__": True, "value": {"value": payload}}

    extracted = _unwrap_interrupt_payload(fake_interrupt)
    opts = _ensure_options(extracted.get("menu", {}))
    assert opts == ["APPROVE", "EXIT"]
