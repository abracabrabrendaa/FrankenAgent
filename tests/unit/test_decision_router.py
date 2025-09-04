#!/usr/bin/env python3
"""
Unit tests: config-driven decision router behavior.
"""

import importlib
import pytest
from unittest.mock import Mock

ROUTER_MOD_PATH = "core.tools.node_types.router_nodes.router_node_type_plugin"


@pytest.fixture
def router_mod():
    try:
        return importlib.import_module(ROUTER_MOD_PATH)
    except ImportError as e:
        pytest.skip(f"Could not import {ROUTER_MOD_PATH}: {e}")


def _build_router(router_mod, cfg):
    plugin = router_mod.RouterNodePlugin()
    node_config = Mock()
    node_config.name = "qa_hitl_router"
    node_config.config = cfg
    return plugin.create_node_function(node_config)


@pytest.mark.asyncio
async def test_map_routes_and_latch_clear(router_mod):
    cfg = {
        "decision_field": "user_decision",
        "iteration_field": "iteration_count",
        "max_iterations": 5,
        "clear_latch": True,
        "latch_keys": ["user_decision", "hitl_response", "_hitl_seen", "_hitl_completed"],
        "map": {"APPROVE": "create_agent_file", "EXIT": "finalize"},
        "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
        "default_goto": "finalize",
    }
    router = _build_router(router_mod, cfg)

    state = {"user_decision": "APPROVE", "iteration_count": 2, "hitl_response": {"x": 1}}
    cmd = await router(state)
    assert cmd.goto == "create_agent_file"
    # latch cleared
    assert "user_decision" not in cmd.update
    assert "hitl_response" not in cmd.update
    # iteration unchanged
    assert cmd.update.get("iteration_count") == 2


@pytest.mark.asyncio
async def test_refine_increments_and_routes(router_mod):
    cfg = {
        "decision_field": "user_decision",
        "iteration_field": "iteration_count",
        "max_iterations": 5,
        "clear_latch": True,
        "map": {"APPROVE": "create_agent_file", "EXIT": "finalize"},
        "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
        "default_goto": "finalize",
    }
    router = _build_router(router_mod, cfg)

    # under cap -> designer
    state = {"user_decision": "REFINE", "iteration_count": 4}
    cmd = await router(state)
    assert cmd.goto == "designer"
    assert cmd.update["iteration_count"] == 5

    # at cap -> finalize, still increments by policy
    state = {"user_decision": "REFINE", "iteration_count": 5}
    cmd = await router(state)
    assert cmd.goto == "finalize"
    assert cmd.update["iteration_count"] == 6


@pytest.mark.asyncio
async def test_default_path_when_undecided(router_mod):
    cfg = {
        "decision_field": "user_decision",
        "iteration_field": "iteration_count",
        "max_iterations": 5,
        "clear_latch": True,
        "map": {"APPROVE": "create_agent_file", "EXIT": "finalize"},
        "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
        "default_goto": "finalize",
        "extra_update": {"phase": "post_hitl"},
    }
    router = _build_router(router_mod, cfg)

    state = {"iteration_count": 2}
    cmd = await router(state)
    assert cmd.goto == "finalize"
    assert cmd.update["iteration_count"] == 2
    assert cmd.update["phase"] == "post_hitl"


