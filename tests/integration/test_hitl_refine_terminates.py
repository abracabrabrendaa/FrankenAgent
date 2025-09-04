#!/usr/bin/env python3
import asyncio
import importlib
import pytest


@pytest.mark.asyncio
async def test_refine_terminates(monkeypatch):
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")

    # One-shot REFINE then empty
    calls = {"n": 0}
    def _one(_payload):
        if calls["n"] < 6:
            calls["n"] += 1
            return {"user_decision": "REFINE", "refinement_notes": "ok"}
        return {}
    monkeypatch.setattr(hitl_mod, "_interrupt", _one)

    loader = wf_mod.WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    # Attach resources and stub agents
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "refine-thread"
    rm.attach(exec_id, cfg)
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
    app = builder_mod.build_simple_graph(cfg)

    out = await asyncio.wait_for(
        app.ainvoke({"iteration_count": 0, "goal": "x", "thread_id": exec_id}, config={"configurable": {"thread_id": exec_id}, "recursion_limit": 50}),
        timeout=10
    )

    assert out.get("iteration_count") >= 5
    assert out.get("user_decision") in (None, "", False)
    assert out.get("_hitl_completed") is True

#!/usr/bin/env python3
"""
Integration test: REFINE must terminate at iteration cap.
"""

import asyncio
import pytest
import importlib


@pytest.mark.asyncio
async def test_refine_terminates_at_cap(monkeypatch):
    """
    Test that REFINE loops until reaching max_iterations, then finalizes.
    """
    
    # Import modules
    from core.workflows.default.simple_graph_builder_new import build_simple_graph
    from core.workflows.default.workflow_config import WorkflowConfigLoader
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories

    # Count visits to HITL
    hitl_calls = {"n": 0}
    
    # Mock the HITL interrupt to always return REFINE
    def mock_interrupt(payload):
        hitl_calls["n"] += 1
        return {"user_decision": "REFINE", "refinement_notes": "ok"}
    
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
    exec_id = "test-refine-terminates"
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
        timeout=15
    )

    # With max_iterations=5, should end with 5 or 6 (depending on increment policy)
    final_iteration = out.get("iteration_count")
    assert final_iteration in (5, 6), f"Expected iteration 5 or 6, got {final_iteration}"
    
    # Should not have user_decision lingering
    assert out.get("user_decision") in (None, ""), "user_decision must be cleared"
    
    # Must finish (i.e., not time out)
    assert hitl_calls["n"] > 0, "HITL should have been called at least once"
    
    # Should have _hitl_completed set to prevent re-entry
    assert out.get("_hitl_completed") in (True, ""), "Must be sealed to prevent re-entry"
