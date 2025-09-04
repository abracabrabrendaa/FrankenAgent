#!/usr/bin/env python3
import importlib
import asyncio
import re
import pytest


@pytest.mark.asyncio
async def test_hitl_exit_no_loop(monkeypatch, capsys):
    # Monkeypatch HITL interrupt to return EXIT
    hitl_mod = importlib.import_module("core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2")
    calls = {"n": 0}
    def _one_shot_exit(_payload):
        if calls["n"] == 0:
            calls["n"] += 1
            return {"user_decision": "EXIT"}
        return {}
    monkeypatch.setattr(hitl_mod, "_interrupt", _one_shot_exit)

    # Build real workflow graph
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")

    loader = wf_mod.WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    # Attach resources for this execution (agent ports, workflow_config)
    from core.tools.runtime.resource_manager import ResourceManager
    # Ensure tool is registered by importing its wrapper module
    import core.tools.node_types.tool_nodes.wrappers.agent_registration_tool  # noqa: F401
    rm = ResourceManager()
    exec_id = "test-thread-approve"
    rm.attach(exec_id, cfg)

    # Register stubbed agent ports to avoid external LLM calls
    from core.tools.runtime.thread_registry import register_factories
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

    # Run once with minimal state
    state_in = {"iteration_count": 0, "goal": "x", "user_request": "x", "thread_id": exec_id}
    out = await app.ainvoke(state_in, config={"configurable": {"thread_id": exec_id}})

    # Capture router prints
    captured = capsys.readouterr().out
    assert "[router_mapped_decision]" in captured
    assert re.search(r"decision=EXIT.*target=finalize", captured)

    # user_decision cleared and not returned by finalize/next
    assert out.get("user_decision") is None

    # app-level result won't expose goto; we rely on logs assertion above and cleared latch
    # no iteration bump on EXIT
    assert out.get("iteration_count", 0) == 0

