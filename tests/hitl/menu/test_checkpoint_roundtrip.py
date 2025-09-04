import json
from core.workflows.utils.hitl_cli_driver import _unwrap_interrupt_payload


def _simulate_checkpoint_roundtrip(payload: dict) -> dict:
    # Simulate LangGraph serializing nested interrupt shapes and resuming later
    # Wrap: {"__interrupt__": True, "value": {"value": payload}}
    return {"__interrupt__": True, "value": {"value": payload}}


def test_coder_menu_survives_roundtrip_flattened_options():
    original = {
        "type": "hitl_review",
        "node_name": "coder",
        "prompt": "Coder: proceed?",
        "menu": {"options": ["APPROVE", "EXIT"], "descriptions": {"EXIT": "Stop"}},
        "options": ["APPROVE", "EXIT"],
        "descriptions": {"EXIT": "Stop"},
    }
    wrapped = _simulate_checkpoint_roundtrip(original)
    extracted = _unwrap_interrupt_payload(wrapped)

    # If this fails, pruning/shape-change eliminated expected keys before UI
    assert extracted.get("options") == ["APPROVE", "EXIT"]
    assert extracted.get("menu", {}).get("options") in (["APPROVE", "EXIT"], None)

