#!/usr/bin/env python3
"""
Test #2: Fingerprint the router - prove state was touched by it

Wrap the router callable to stamp a fingerprint in update. If fingerprint absent 
at the end: router didn't run.
"""

import asyncio
import importlib
import pytest


@pytest.mark.asyncio
async def test_router_fingerprints_state(monkeypatch):
    """Test that the router leaves a fingerprint in the state."""
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    rplug_mod = importlib.import_module("core.tools.node_types.router_nodes.router_node_type_plugin")
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")

    # Force APPROVE
    monkeypatch.setattr(hitl_mod, "_interrupt", lambda payload: {"user_decision": "APPROVE"})

    # Intercept creation of router node callable and wrap only qa_hitl_router
    from core.tools.node_types.base.node_type_registry import get_node_type_registry
    registry = get_node_type_registry()
    orig_create = registry.create_node_function

    def wrapped_create(node_config):
        fn = orig_create(node_config)
        if node_config.name == "qa_hitl_router":
            async def wrapper(state, config=None, runtime=None):
                cmd = await fn(state, config, runtime)
                upd = dict(cmd.update)
                upd["_router_fp"] = "qa_hitl_router"
                from langgraph.types import Command
                return Command(goto=cmd.goto, update=upd)
            return wrapper
        return fn

    monkeypatch.setattr(registry, "create_node_function", wrapped_create)

    cfg = wf_mod.WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    # Attach resources for this execution (agent ports, workflow_config)
    from core.tools.runtime.resource_manager import ResourceManager
    from core.tools.runtime.thread_registry import register_factories
    
    # Ensure tool is registered by importing its wrapper module
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "test-router-fingerprint"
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

    out = await asyncio.wait_for(app.ainvoke({"iteration_count": 0, "goal": "x", "thread_id": exec_id}, config={"configurable": {"thread_id": exec_id}}), timeout=5)
    
    # Debug: print the final state to see what we got
    print(f"DEBUG: Final state keys: {list(out.keys())}")
    print(f"DEBUG: Final state: {out}")
    
    assert out.get("_router_fp") == "qa_hitl_router", "Router never ran or its update was clobbered"
