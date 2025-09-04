#!/usr/bin/env python3
"""
Unit tests for HITL node guard against re-entry.
"""

import pytest
import importlib


@pytest.mark.asyncio
async def test_hitl_skips_when_completed(monkeypatch):
    """Test that HITL node skips execution when _hitl_completed=True."""
    mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    
    # Mock the interrupt function to track calls
    called = {"n": 0}
    def mock_interrupt(payload):
        called["n"] += 1
        return {"user_decision": "APPROVE"}
    
    monkeypatch.setattr(mod, "_interrupt", mock_interrupt)
    
    # Create HITL node instance
    plugin = mod.HITLNodePluginV2()
    node_config = type('MockNode', (), {
        'name': 'qa_hitl',
        'config': {'prompt': 'Test prompt'}
    })()
    
    hitl_function = plugin.create_node_function(node_config)
    
    # Test 1: HITL should execute normally when not completed
    state = {"goal": "test", "verdict": "PASS"}
    result = await hitl_function(state)
    
    assert called["n"] == 1, "interrupt should be called when not completed"
    assert "user_decision" in result
    
    # Test 2: HITL should skip when _hitl_completed=True
    state_completed = {"goal": "test", "verdict": "PASS", "_hitl_completed": True}
    result_completed = await hitl_function(state_completed)
    
    assert called["n"] == 1, "interrupt must not be called when _hitl_completed=True"
    assert result_completed == {}, "should return empty dict when completed"
    
    # Test 3: HITL should skip when per-node meta shows completed
    state_meta_completed = {
        "goal": "test", 
        "verdict": "PASS", 
        "_hitl_meta": {"qa_hitl": {"completed": True}}
    }
    result_meta = await hitl_function(state_meta_completed)
    
    assert called["n"] == 1, "interrupt must not be called when meta shows completed"
    assert result_meta == {}, "should return empty dict when meta shows completed"


@pytest.mark.asyncio
async def test_hitl_respects_both_completion_flags(monkeypatch):
    """Test that HITL respects both _hitl_completed and _hitl_meta completion flags."""
    mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    
    # Mock the interrupt function
    called = {"n": 0}
    def mock_interrupt(payload):
        called["n"] += 1
        return {"user_decision": "APPROVE"}
    
    monkeypatch.setattr(mod, "_interrupt", mock_interrupt)
    
    # Create HITL node instance
    plugin = mod.HITLNodePluginV2()
    node_config = type('MockNode', (), {
        'name': 'qa_hitl',
        'config': {'prompt': 'Test prompt'}
    })()
    
    hitl_function = plugin.create_node_function(node_config)
    
    # Test: HITL should skip when either flag is set
    test_cases = [
        {"_hitl_completed": True},
        {"_hitl_meta": {"qa_hitl": {"completed": True}}},
        {"_hitl_completed": True, "_hitl_meta": {"qa_hitl": {"completed": True}}}
    ]
    
    for i, state in enumerate(test_cases):
        state["goal"] = "test"
        state["verdict"] = "PASS"
        
        result = await hitl_function(state)
        
        assert result == {}, f"Test case {i+1} should return empty dict"
        assert called["n"] == 0, f"Test case {i+1} should not call interrupt"
