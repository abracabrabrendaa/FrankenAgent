#!/usr/bin/env python3
"""
Unit tests for qa_hitl_router to catch and prevent APPROVE loop issues.
"""

import pytest
from langgraph.types import Command

# Import the router plugin
from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
from core.workflows.default.workflow_config import WorkflowNode
from unittest.mock import Mock

BASE_CFG = {
    "decision_field": "user_decision",
    "iteration_field": "iteration_count",
    "max_iterations": 5,
    "clear_latch": True,
    "latch_keys": ["user_decision", "hitl_response", "_hitl_seen", "_hitl_completed"],
    "map": {"APPROVE": "create_agent_file", "EXIT": "finalize"},
    "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
    "default_goto": "finalize"
}

@pytest.fixture
def router():
    """Create a router instance for testing."""
    plugin = RouterNodePlugin()
    node_config = Mock()
    node_config.name = "qa_hitl_router"
    node_config.config = BASE_CFG
    return plugin.create_node_function(node_config)

@pytest.mark.asyncio
async def test_router_approve_clears_and_routes(router):
    """Test that APPROVE clears the latch and routes correctly."""
    state = {"user_decision": "APPROVE", "hitl_response": {"x": 1}, "iteration_count": 0}
    cmd = await router(state)
    
    assert isinstance(cmd, Command)
    assert cmd.goto == "create_agent_file"
    
    # Latch must be cleared
    assert cmd.update is not None
    assert cmd.update.get("user_decision") == ""
    assert cmd.update.get("hitl_response") == ""
    assert cmd.update.get("_hitl_seen") == ""
    
    # Completion flag MUST be True to block re-entry
    assert cmd.update.get("_hitl_completed") is True

@pytest.mark.asyncio
async def test_router_exit_clears_and_routes_final(router):
    """Test that EXIT clears the latch and routes to finalize."""
    state = {"user_decision": "EXIT", "hitl_response": {"x": 1}, "iteration_count": 2}
    cmd = await router(state)
    
    assert cmd.goto == "__end__"
    assert cmd.update is not None
    assert cmd.update.get("user_decision") == ""
    assert cmd.update.get("hitl_response") == ""
    assert cmd.update.get("_hitl_completed") is True

@pytest.mark.asyncio
async def test_router_refine_increments_and_loops_below_cap(router):
    """Test that REFINE increments and loops when under cap."""
    state = {"user_decision": "REFINE", "iteration_count": 3}
    cmd = await router(state)
    
    assert cmd.goto == "designer"
    assert cmd.update is not None
    assert cmd.update["iteration_count"] == 4
    assert cmd.update.get("_hitl_completed") is True
    assert cmd.update.get("user_decision") == ""

@pytest.mark.asyncio
async def test_router_refine_finalizes_at_cap(router):
    """Test that REFINE finalizes when at or over cap."""
    state = {"user_decision": "REFINE", "iteration_count": 5}
    cmd = await router(state)
    
    assert cmd.goto == "__end__"
    # Increments by policy even at cap
    assert cmd.update is not None
    assert cmd.update["iteration_count"] == 6
    assert cmd.update.get("_hitl_completed") is True

@pytest.mark.asyncio
async def test_router_no_decision_defaults_to_finalize(router):
    """Test that no decision defaults to finalize with latch cleared."""
    state = {"iteration_count": 2}
    cmd = await router(state)
    
    assert cmd.goto == "__end__"
    assert cmd.update is not None
    assert cmd.update.get("iteration_count") == 2
    assert cmd.update.get("_hitl_completed") is True

@pytest.mark.asyncio
async def test_router_unknown_decision_fallbacks_to_finalize(router):
    """Test that unknown decisions fallback to finalize."""
    state = {"user_decision": "UNKNOWN", "iteration_count": 1}
    cmd = await router(state)
    
    assert cmd.goto == "__end__"
    assert cmd.update is not None
    assert cmd.update.get("_hitl_completed") is True
    assert cmd.update.get("user_decision") == ""
