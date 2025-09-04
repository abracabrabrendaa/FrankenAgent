#!/usr/bin/env python3
"""
Test #1: Execution trace - assert qa_hitl_router actually runs

LangGraph can stream debug events with node names. If the router never appears, 
you know it's bypassed.
"""

import asyncio
import importlib
import pytest


@pytest.mark.asyncio
async def test_trace_includes_router(monkeypatch):
    """Test that the execution trace includes the qa_hitl_router node."""
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")

    # Force APPROVE to avoid REFINE loops
    monkeypatch.setattr(hitl_mod, "_interrupt", lambda payload: {"user_decision": "APPROVE"})

    cfg = wf_mod.WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    # Attach resources for this execution (agent ports, workflow_config)
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories
    
    # Ensure tool is registered by importing its wrapper module
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "test-trace-router"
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

    nodes_seen = []

    async def run():
        # Use astream_events for debug events
        async for event in app.astream_events(
            {"iteration_count": 0, "goal": "x", "thread_id": exec_id},
            config={"configurable": {"thread_id": exec_id}, "recursion_limit": 12},
        ):
            # Check for node start events
            if event.get("event") == "on_chain_start":
                nodes_seen.append(event.get("name"))
        
        return await app.ainvoke({"iteration_count": 0, "goal": "x", "thread_id": exec_id}, config={"configurable": {"thread_id": exec_id}})

    out = await asyncio.wait_for(run(), timeout=6)

    # Must see the router between qa_hitl and next hop
    assert "qa_hitl" in nodes_seen, f"never visited qa_hitl; got {nodes_seen}"
    assert "qa_hitl_router" in nodes_seen, f"router not hit; got {nodes_seen}"
    
    # Stronger: check ordering – router should come right after qa_hitl at least once
    pairs = list(zip(nodes_seen, nodes_seen[1:]))
    assert ("qa_hitl", "qa_hitl_router") in pairs, f"qa_hitl did not hand to router; pairs={pairs}"

    # And latch must be cleared (router did work)
    assert out.get("user_decision") in (None, "", False)
