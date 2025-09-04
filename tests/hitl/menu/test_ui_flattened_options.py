import builtins
from core.frameworks.langgraph.core.hitl_ui import handle_interrupt_cli


def test_ui_renders_flattened_options_and_no_default(capsys, monkeypatch):
    payload = {
        "prompt": "Coder: proceed with this output or exit?",
        "options": ["APPROVE", "EXIT"],
        "descriptions": {
            "APPROVE": "Continue to QA",
            "EXIT": "Stop the workflow",
        },
        "context": {"workflow_name": "agent_creation_hitl"},
    }

    # Simulate choosing the first option (APPROVE)
    monkeypatch.setattr(builtins, "input", lambda *_args, **_kw: "1")

    decision = handle_interrupt_cli(payload)
    out = capsys.readouterr().out

    # Ensure only two options were rendered and no REFINE default was shown
    assert "1. APPROVE" in out
    assert "2. EXIT" in out
    assert "REFINE" not in out

    # Ensure decision maps correctly
    assert decision.get("user_decision") == "APPROVE"

