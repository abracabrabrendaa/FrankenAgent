#!/usr/bin/env python3
"""
Edge-case unit tests for HITL decision-only contract (no increment in HITL node).
Increment/routing is validated in router tests.
"""

import importlib
import pytest
from unittest.mock import Mock, patch

HITL_MOD_PATH = "core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2"

@pytest.fixture
def hitl_mod():
    """Import the HITL module"""
    try:
        return importlib.import_module(HITL_MOD_PATH)
    except ImportError as e:
        pytest.skip(f"Could not import {HITL_MOD_PATH}: {e}")

@pytest.fixture
def mock_interrupt():
    """Mock the interrupt function"""
    with patch(f"{HITL_MOD_PATH}._interrupt") as mock:
        yield mock

@pytest.mark.parametrize("start,decision", [
    (0, "REFINE"), (1, "REFINE"), (4, "REFINE"), (5, "REFINE")
])
def test_hitl_does_not_increment_anymore(hitl_mod, mock_interrupt, start, decision):
    """HITL output should not contain iteration_count regardless of start/decision."""
    mock_interrupt.return_value = {"user_decision": decision}
    state = {"iteration_count": start, "goal": "test"}
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "test_hitl"
    node_config.config = {
        "prompt": "Test prompt",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread"}}
    import asyncio
    result = asyncio.run(node_function(state, config))
    assert "iteration_count" not in result

def test_missing_iteration_is_irrelevant(hitl_mod, mock_interrupt):
    """Missing iteration_count should not appear in HITL output"""
    mock_interrupt.return_value = {"user_decision": "REFINE"}
    
    state = {"goal": "test"}  # No iteration_count
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "test_hitl"
    node_config.config = {
        "prompt": "Test prompt",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread"}}
    
    import asyncio
    result = asyncio.run(node_function(state, config))
    assert "iteration_count" not in result

def test_non_numeric_iteration_is_ignored(hitl_mod, mock_interrupt):
    """Non-numeric iteration_count should not break HITL output contract"""
    mock_interrupt.return_value = {"user_decision": "REFINE"}
    
    # Test various non-numeric values
    test_cases = [
        {"iteration_count": "invalid"},
        {"iteration_count": None},
        {"iteration_count": ""},
        {"iteration_count": "0"},  # String number
    ]
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "test_hitl"
    node_config.config = {
        "prompt": "Test prompt",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread"}}
    
    for test_state in test_cases:
        test_state["goal"] = "test"
        
        try:
            import asyncio
            result = asyncio.run(node_function(test_state, config))
            assert "iteration_count" not in result
                
        except Exception as e:
            pytest.fail(f"Should handle {test_state['iteration_count']} gracefully, but raised {e}")

def test_no_iteration_change_for_any_decision(hitl_mod, mock_interrupt):
    """HITL never changes iteration_count; router is responsible."""
    decisions = ["APPROVE", "EXIT", "SKIP", "RETRY"]
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "test_hitl"
    node_config.config = {
        "prompt": "Test prompt",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread"}}
    
    for decision in decisions:
        mock_interrupt.return_value = {"user_decision": decision}
        
        state = {"iteration_count": 3, "goal": "test"}
        import asyncio
        result = asyncio.run(node_function(state, config))
        assert "iteration_count" not in result

def test_decision_preserves_contract_fields_only(hitl_mod, mock_interrupt):
    """HITL returns only decision-related fields, nothing else."""
    mock_interrupt.return_value = {"user_decision": "REFINE"}
    
    original_state = {
        "iteration_count": 2,
        "goal": "Create agent",
        "verdict": "Needs work",
        "reason": "Missing validation",
        "issues": ["No error handling"],
        "suggestions": ["Add try-catch"],
        "custom_field": "should_preserve",
        "nested": {"data": "should_preserve"}
    }
    
    plugin = hitl_mod.HITLNodePluginV2()
    node_config = Mock()
    node_config.name = "test_hitl"
    node_config.config = {
        "prompt": "Test prompt",
        "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]}
    }
    
    node_function = plugin.create_node_function(node_config)
    config = {"configurable": {"thread_id": "test-thread"}}
    
    import asyncio
    result = asyncio.run(node_function(original_state, config))
    assert set(result.keys()) <= {"user_decision", "refinement_notes", "hitl_response"}
