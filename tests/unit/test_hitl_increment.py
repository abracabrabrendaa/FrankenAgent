#!/usr/bin/env python3
"""
Unit test: HITL node returns only decisions (no iteration bump). Routing/increment is handled by router.
"""

import importlib
import pytest
from unittest.mock import Mock, patch

# Adjust import to your actual module path
HITL_MOD_PATH = "core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2"

@pytest.fixture
def hitl_mod():
    """Import the HITL module"""
    try:
        mod = importlib.import_module(HITL_MOD_PATH)
        return mod
    except ImportError as e:
        pytest.skip(f"Could not import {HITL_MOD_PATH}: {e}")

@pytest.fixture
def mock_interrupt():
    """Mock the interrupt function to return a REFINE decision"""
    with patch(f"{HITL_MOD_PATH}._interrupt") as mock:
        mock.return_value = {
            "user_decision": "REFINE",
            "refinement_notes": "Fix the agent spec"
        }
        yield mock

@pytest.mark.asyncio
async def test_hitl_returns_decision_only_on_refine(hitl_mod, mock_interrupt):
    """HITL returns decision/refinement_notes; does not change iteration_count."""
    # Arrange: minimal state with iteration_count present
    state = {
        "iteration_count": 2,
        "goal": "Create a test agent",
        "verdict": "Needs improvement",
        "reason": "Agent spec incomplete",
        "issues": ["Missing error handling"],
        "suggestions": ["Add try-catch blocks"]
    }

    # Act: call the actual node entrypoint
    # Get the node function from the plugin
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "qa_hitl"
    node_config.config = {
        "prompt": "Review QA results and decide what to do next",
        "menu_config": {
            "options": ["APPROVE", "REFINE", "EXIT"],
            "descriptions": {
                "APPROVE": "Accept the current result and continue",
                "REFINE": "Loop back to designer with notes",
                "EXIT": "Stop the workflow"
            }
        }
    }
    
    node_function = plugin.create_node_function(node_config)
    
    # Mock config to simulate LangGraph context
    config = {
        "configurable": {
            "thread_id": "test-thread-123"
        }
    }
    
    # Act: call the node function (await the coroutine)
    result = await node_function(state, config)
    
    # Assert: decision only, no iteration bump or unrelated merges
    assert result.get("user_decision") == "REFINE"
    assert "iteration_count" not in result
    assert result.get("refinement_notes") == "Fix the agent spec"

def test_hitl_preserves_iteration_on_approve(hitl_mod, mock_interrupt):
    """HITL does not touch iteration_count for APPROVE either (no iteration field)."""
    # Mock to return APPROVE instead
    mock_interrupt.return_value = {
        "user_decision": "APPROVE",
        "agent_feedback": "Looks good"
    }
    
    state = {"iteration_count": 3, "goal": "Create a test agent"}
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "qa_hitl"
    node_config.config = {
        "prompt": "Review QA results and decide what to do next",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread-123"}}

    # Fix: await the async function
    import asyncio
    result = asyncio.run(node_function(state, config))
    
    # Assert: iteration_count not present in HITL output
    assert result.get("user_decision") == "APPROVE"
    assert "iteration_count" not in result

def test_hitl_preserves_iteration_on_exit(hitl_mod, mock_interrupt):
    """EXIT returns decision only; no iteration field in HITL output."""
    # Mock to return EXIT instead
    mock_interrupt.return_value = {
        "user_decision": "EXIT",
        "agent_feedback": "User requested exit"
    }
    
    state = {"iteration_count": 1, "goal": "Create a test agent"}
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "qa_hitl"
    node_config.config = {
        "prompt": "Review QA results and decide what to do next",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread-123"}}

    # Fix: await the async function
    import asyncio
    result = asyncio.run(node_function(state, config))
    
    # Assert: iteration_count not present
    assert result.get("user_decision") == "EXIT"
    assert "iteration_count" not in result

def test_hitl_handles_missing_iteration_count(hitl_mod, mock_interrupt):
    """Missing iteration_count is irrelevant to HITL output; decision only."""
    state = {"goal": "Create a test agent"}  # No iteration_count
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "qa_hitl"
    node_config.config = {
        "prompt": "Review QA results and decide what to do next",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread-123"}}

    # Fix: await the async function
    import asyncio
    result = asyncio.run(node_function(state, config))
    
    # Assert: decision only
    assert result.get("user_decision") == "REFINE"
    assert "iteration_count" not in result
