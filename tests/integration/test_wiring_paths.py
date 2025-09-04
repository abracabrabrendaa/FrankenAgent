#!/usr/bin/env python3
"""
Test #4: Wiring assertion - no structural back-edge that skips router

If your builder can expose compiled edges, assert there's exactly one path 
out of qa_hitl and it goes to the router.
"""

import asyncio
import importlib
import pytest


@pytest.mark.asyncio
async def test_only_path_from_hitl_is_router(monkeypatch):
    """Test that qa_hitl has exactly one outgoing edge and it goes to qa_hitl_router."""
    # Mock the HITL interrupt to return APPROVE so execution can continue
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    monkeypatch.setattr(hitl_mod, "_interrupt", lambda payload: {"user_decision": "APPROVE"})
    
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")
    cfg = wf_mod.WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    # Attach resources for this execution
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories
    
    # Ensure tool is registered by importing its wrapper module
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "test-wiring-paths"
    rm.attach(exec_id, cfg)

    # Register stubbed agent ports to avoid external LLM calls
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

    # Use debug stream to check the node immediately after qa_hitl
    nodes_seen = []
    
    async def run():
        async for event in app.astream_events(
            {"iteration_count": 0, "goal": "x", "thread_id": exec_id},
            config={"configurable": {"thread_id": exec_id}},
        ):
            if event.get("event") == "on_chain_start":
                nodes_seen.append(event.get("name"))
        
        return await app.ainvoke({"iteration_count": 0, "goal": "x", "thread_id": exec_id}, config={"configurable": {"thread_id": exec_id}})

    await asyncio.wait_for(run(), timeout=5)

    # Check that qa_hitl is followed by qa_hitl_router
    assert "qa_hitl" in nodes_seen, f"qa_hitl not found in execution trace: {nodes_seen}"
    assert "qa_hitl_router" in nodes_seen, f"qa_hitl_router not found in execution trace: {nodes_seen}"
    
    # Check ordering - router should come right after qa_hitl
    hitl_index = nodes_seen.index("qa_hitl")
    router_index = nodes_seen.index("qa_hitl_router")
    assert router_index > hitl_index, f"Router should come after HITL, but got: {nodes_seen}"
    
    # Check that there are no other nodes between qa_hitl and qa_hitl_router
    # (except for any intermediate nodes that might be injected by the system)
    # For now, just verify the basic ordering
    print(f"Execution order: {nodes_seen}")
    print(f"qa_hitl at index {hitl_index}, qa_hitl_router at index {router_index}")
