#!/usr/bin/env python3
"""
Integration test: EXIT must immediately finalize without looping.
"""

import asyncio
import pytest
import importlib


@pytest.mark.asyncio
async def test_exit_finalizes_no_loop(monkeypatch):
    """
    Test that EXIT immediately finalizes without any looping.
    """
    
    # Import modules
    from core.workflows.default.simple_graph_builder_new import build_simple_graph
    from core.workflows.default.workflow_config import WorkflowConfigLoader
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories

    # Count visits to HITL
    hitl_calls = {"n": 0}
    
    # Mock the HITL interrupt to return EXIT
    def mock_interrupt(payload):
        hitl_calls["n"] += 1
        return {"user_decision": "EXIT"}
    
    # Patch the interrupt function
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    monkeypatch.setattr(hitl_mod, "_interrupt", mock_interrupt)

    # Build workflow
    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    
    # Attach resources for this execution (agent ports, workflow_config)
    from core.tools.runtime.resource_manager import ResourceManager
    # Ensure tool is registered by importing its wrapper module
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "test-exit-finalizes"
    rm.attach(exec_id, cfg)

    # Stub agents
    class StubPort:
        def __init__(self, payload):
            self.payload = payload
        async def execute(self, inputs):
            return self.payload
    
    register_factories(exec_id, {
        "agent.designer_agent_v2": lambda: StubPort({
            "agent_spec": "spec",
            "designeragent_v2_metadata": {}
        }),
        "agent.coder_agent_v2": lambda: StubPort({
            "code": "print('ok')",
            "metadata": {"agent_name": "x", "version": "1.0.0"}
        }),
        "agent.qa_agent_v2": lambda: StubPort({
            "verdict": "PASS",
            "reason": "",
            "issues": [],
            "suggestions": [],
            "qa_agent_v2_metadata": {}
        }),
        "workflow_config": lambda: cfg,
    })

    app = build_simple_graph(cfg)

    state_in = {
        "iteration_count": 0, 
        "goal": "x", 
        "user_request": "x", 
        "thread_id": exec_id
    }
    
    out = await asyncio.wait_for(
        app.ainvoke(state_in, config={"configurable": {"thread_id": exec_id}}), 
        timeout=10
    )

    # Assertions
    assert hitl_calls["n"] == 1, f"Expected one HITL visit, got {hitl_calls['n']}"
    assert out.get("iteration_count", 0) == 0, "EXIT must not bump the counter"
    assert out.get("user_decision") in (None, ""), "Latch must be cleared"
    assert out.get("_hitl_completed") in (True, ""), "Must be sealed to prevent re-entry"
    
    # Should have finalize outputs
    assert "file_path" in out or "registration_status" in out, "Should have finalize outputs"
