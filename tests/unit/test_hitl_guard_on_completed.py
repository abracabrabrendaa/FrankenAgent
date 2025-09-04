#!/usr/bin/env python3
"""
Test #3: Guard for re-entry - HITL must not re-emit a decision when sealed

Even if the router runs, a misbehaving HITL can re-inject "APPROVE". 
This unit test prevents that.
"""

import importlib
import pytest


@pytest.mark.asyncio
async def test_hitl_skips_when_completed(monkeypatch):
    """Test that HITL skips execution when _hitl_completed=True."""
    mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    
    called = {"n": 0}
    monkeypatch.setattr(mod, "_interrupt", lambda payload: called.__setitem__("n", called["n"]+1))
    
    # Create HITL node instance
    plugin = mod.HITLNodePluginV2()
    node_config = type('MockNode', (), {
        'name': 'qa_hitl',
        'config': {'prompt': 'Test prompt'}
    })()
    
    hitl_function = plugin.create_node_function(node_config)
    
    # Test: HITL should skip when _hitl_completed=True
    state = {"_hitl_completed": True}
    out = await hitl_function(state)
    
    assert called["n"] == 0, "HITL must not call interrupt after completion"
    assert isinstance(out, dict) and not out, "HITL should not re-emit a decision when sealed"
