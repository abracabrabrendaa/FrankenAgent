import pytest

# Test 1: verify that with_hitl passes through menu options unchanged

from core.tools.hitl import with_hitl


def test_hitl_wrapper_menu_passthrough(monkeypatch):
    """Ensure the menu_config options defined in the node config reach the interrupt payload unchanged."""

    # --- Arrange ---------------------------------------------------------
    menu_cfg = {"options": ["APPROVE", "EXIT"]}

    # Use a dictionary that matches NodeConfig type (Union[WorkflowNode, Dict[str, Any]])
    node_cfg = {
        "name": "coder",
        "node_type": "agent",
        "hitl": {"enabled": True, "mode": "post", "menu_config": menu_cfg},
        "outputs": ["user_decision"],
        "config": {},
    }

    # Base function simply returns a known result
    async def base_fn(state, *_, **__):
        return {"output": "hello"}

    captured_payload = {}

    # Stub interrupt callable that records payload then returns an APPROVE decision
    def fake_interrupt(payload):
        nonlocal captured_payload
        captured_payload = payload
        # Return minimal decision so wrapper continues
        return {"user_decision": "APPROVE"}

    # Monkeypatch interrupt resolver to use our fake interrupt
    monkeypatch.setattr("core.tools.hitl.utils.get_langgraph_interrupt", lambda: fake_interrupt)

    # Wrap node
    wrapped = with_hitl(node_cfg["name"], node_cfg, base_fn)

    # --- Act -------------------------------------------------------------
    import asyncio

    result = asyncio.run(wrapped({}))

    # --- Assert ----------------------------------------------------------
    # The payload fed to interrupt should have identical options array
    assert captured_payload["menu"]["options"] == ["APPROVE", "EXIT"], "Menu options were mutated"
    # Wrapper should copy user_decision field into result via post-mode path
    assert result.get("user_decision") == "APPROVE"
    print("✅ wrapper preserved menu options correctly")


# Test 2: verify CLI UI prints only the specified options

from core.frameworks.langgraph.core.hitl_ui import handle_interrupt_cli  # type: ignore


def test_hitl_ui_renders_exact_menu(monkeypatch, capsys):
    """UI should list exactly the options provided—no extra defaults."""

    payload = {
        "prompt": "Review coder output",
        "menu": {"options": ["APPROVE", "EXIT"], "descriptions": {}},
    }

    # Simulate user selecting the first option (APPROVE)
    monkeypatch.setattr("builtins.input", lambda _: "1")

    decision = handle_interrupt_cli(payload)

    captured = capsys.readouterr().out

    # Should contain the two options and not contain REFINE
    assert "1. APPROVE" in captured
    assert "2. EXIT" in captured
    assert "REFINE" not in captured
    assert decision["user_decision"].upper() == "APPROVE"
    print("✅ UI rendered only APPROVE/EXIT as expected")
