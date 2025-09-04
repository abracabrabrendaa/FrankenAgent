#!/usr/bin/env python3
"""
Decision router approval/exit behavior under real-ish conditions.

Simulates:
- APPROVE: routes to create_agent_file and clears latch keys; no iteration changes.
- EXIT: routes to finalize and clears latch keys; no iteration changes.
- No-loop: after applying router updates, re-calling with cleared decision returns default finalize.
"""

import importlib
import pytest
from unittest.mock import Mock

ROUTER_MOD_PATH = "core.tools.node_types.router_nodes.router_node_type_plugin"


def _build_router(router_mod, cfg):
    plugin = router_mod.RouterNodePlugin()
    node_config = Mock()
    node_config.name = "qa_hitl_router"
    node_config.config = cfg
    return plugin.create_node_function(node_config)


@pytest.fixture
def cfg():
    return {
        "decision_field": "user_decision",
        "iteration_field": "iteration_count",
        "max_iterations": 5,
        "clear_latch": True,
        "latch_keys": ["user_decision", "hitl_response", "_hitl_seen", "_hitl_completed"],
        "map": {"APPROVE": "create_agent_file", "EXIT": "finalize"},
        "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
        "default_goto": "finalize",
    }


@pytest.mark.asyncio
async def test_approve_routes_and_clears_latch(cfg):
    router_mod = importlib.import_module(ROUTER_MOD_PATH)
    router = _build_router(router_mod, cfg)

    state = {"user_decision": "APPROVE", "iteration_count": 2, "hitl_response": {"x": 1}}
    cmd = await router(state)

    assert cmd.goto == "create_agent_file"
    # latch keys cleared via None updates
    assert cmd.update.get("user_decision") is None
    assert cmd.update.get("hitl_response") is None
    # iteration unchanged (no iteration key in update)
    assert "iteration_count" not in cmd.update


@pytest.mark.asyncio
async def test_exit_routes_to_finalize_and_clears_latch(cfg):
    router_mod = importlib.import_module(ROUTER_MOD_PATH)
    router = _build_router(router_mod, cfg)

    state = {"user_decision": "EXIT", "iteration_count": 3, "hitl_response": {"x": 2}}
    cmd = await router(state)

    assert cmd.goto == "finalize"
    assert cmd.update.get("user_decision") is None
    assert cmd.update.get("hitl_response") is None
    assert "iteration_count" not in cmd.update


@pytest.mark.asyncio
async def test_no_loop_after_approve_applies_clear_then_finalize(cfg):
    router_mod = importlib.import_module(ROUTER_MOD_PATH)
    router = _build_router(router_mod, cfg)

    # First hop: APPROVE
    state = {"user_decision": "APPROVE", "iteration_count": 1, "hitl_response": {"foo": "bar"}}
    cmd1 = await router(state)
    assert cmd1.goto == "create_agent_file"

    # Apply update (simulate merge behavior)
    state_after = dict(state)
    state_after.update(cmd1.update)

    # Second hop: decision should be cleared -> default finalize
    cmd2 = await router(state_after)
    assert cmd2.goto == "finalize"

