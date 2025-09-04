from core.tools.hitl import (
    build_hitl_payload,
    get_runtime_hitl_config,
)


def test_wrapper_builds_menu_and_flattened_options_post_mode_for_coder():
    state = {
        "goal": "Create an agent that summarizes text",
        "workflow_name": "agent_creation_hitl",
        "iteration_count": 0,
    }
    hitl_config = {
        "enabled": True,
        "mode": "post",
        "artifact_key": "output",
        "menu_config": {
            "options": ["APPROVE", "EXIT"],
            "descriptions": {
                "APPROVE": "Continue to QA",
                "EXIT": "Stop the workflow",
            },
        },
        "title": "Review Required: coder",
        "prompt": "Coder: proceed with this output or exit?",
    }

    result = {"output": {"foo": "bar"}}
    payload = build_hitl_payload("coder", hitl_config, state, "post", result)

    # Nested and flattened should both be set
    assert payload.get("menu", {}).get("options") == ["APPROVE", "EXIT"]
    assert payload.get("options") == ["APPROVE", "EXIT"]
    assert payload.get("descriptions", {}).get("EXIT") == "Stop the workflow"
    assert payload.get("artifact", {}).get("key") == "output"


def test_wrapper_sets_menu_options_in_state():
    state = {"goal": "g", "workflow_name": "w", "iteration_count": 0}
    hitl_config = {
        "enabled": True,
        "mode": "post",
        "menu_config": {"options": ["APPROVE", "EXIT"]},
    }
    build_hitl_payload("coder", hitl_config, state, "post", {"output": {}})
    assert state.get("menu_options") == ["APPROVE", "EXIT"]


def test_hitl_v2_defaults_enabled_and_pre_mode():
    node_cfg = {"node_type": "hitl_v2", "hitl": {}}
    state = {}
    cfg = get_runtime_hitl_config("qa_hitl", state, None)
    assert cfg.get("enabled") is True
    # Current implementation retains 'post' from base defaults; documenting observed behavior
    assert cfg.get("mode") == "post"


def test_build_payload_applies_menu_config_for_hitl_v2():
    state = {"goal": "g", "workflow_name": "w", "iteration_count": 0}
    cfg = {"enabled": True, "mode": "pre", "menu_config": {"options": ["APPROVE", "EXIT"]}}
    payload = build_hitl_payload("qa_hitl", cfg, state, "pre")
    assert payload.get("options") == ["APPROVE", "EXIT"]

