#!/usr/bin/env python3
"""
Simple test for minimal HITL workflow to isolate loop issue.
"""

import asyncio
import pytest
import importlib


@pytest.mark.asyncio
async def test_simple_hitl_approve(monkeypatch):
    """Test that simple HITL workflow doesn't loop on APPROVE."""
    
    # Mock the HITL interrupt to return APPROVE
    def mock_interrupt(payload):
        return {"user_decision": "APPROVE"}
    
    # Patch the interrupt function
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    monkeypatch.setattr(hitl_mod, "_interrupt", mock_interrupt)
    
    # Build the simple workflow
    from core.workflows.default.simple_graph_builder_new import build_simple_graph
    from core.workflows.default.workflow_config import WorkflowConfigLoader
    
    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("test_simple_hitl")
    
    app = build_simple_graph(cfg)
    
    # Run with minimal state
    state_in = {"goal": "test"}
    
    out = await asyncio.wait_for(
        app.ainvoke(state_in), 
        timeout=5
    )
    
    # Should have finalize outputs
    assert "result" in out
    assert "user_decision" in out
    assert out["user_decision"] == "APPROVE"
