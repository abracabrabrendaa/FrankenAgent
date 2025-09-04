#!/usr/bin/env python3
import pytest


@pytest.mark.asyncio
async def test_decision_router_approve_clears_and_ends():
    from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
    from core.workflows.default.workflow_config import WorkflowNode
    from langgraph.graph import END

    plugin = RouterNodePlugin()
    node = WorkflowNode(
        name="qa_hitl_router",
        node_type="router",
        config={
            "decision_field": "user_decision",
            "iteration_field": "iteration_count",
            "max_iterations": 5,
            "clear_latch": True,
            "map": {"APPROVE": "finalize"},
            "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
            "default_goto": "finalize",
        },
    )
    fn = plugin.create_node_function(node)

    cmd = await fn({"user_decision": "APPROVE", "iteration_count": 0})
    assert cmd.goto == END
    assert cmd.update.get("user_decision") in (None, "")
    assert cmd.update.get("_hitl_completed") is True


@pytest.mark.asyncio
async def test_decision_router_exit_clears_and_ends():
    from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
    from core.workflows.default.workflow_config import WorkflowNode
    from langgraph.graph import END

    plugin = RouterNodePlugin()
    node = WorkflowNode(
        name="qa_hitl_router",
        node_type="router",
        config={
            "decision_field": "user_decision",
            "iteration_field": "iteration_count",
            "clear_latch": True,
            "map": {"EXIT": "finalize"},
        },
    )
    fn = plugin.create_node_function(node)

    cmd = await fn({"user_decision": "EXIT"})
    assert cmd.goto == END
    assert cmd.update.get("user_decision") in (None, "")
    assert cmd.update.get("_hitl_completed") is True


@pytest.mark.asyncio
async def test_decision_router_refine_increments_and_caps():
    from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
    from core.workflows.default.workflow_config import WorkflowNode
    from langgraph.graph import END

    plugin = RouterNodePlugin()
    node = WorkflowNode(
        name="qa_hitl_router",
        node_type="router",
        config={
            "decision_field": "user_decision",
            "iteration_field": "iteration_count",
            "max_iterations": 5,
            "clear_latch": True,
            "refine": {"value": "REFINE", "increment_by": 1, "goto_under_cap": "designer", "goto_at_or_over_cap": "finalize"},
        },
    )
    fn = plugin.create_node_function(node)

    # Under cap
    cmd1 = await fn({"user_decision": "REFINE", "iteration_count": 4})
    assert cmd1.goto == "designer"
    assert cmd1.update.get("iteration_count") == 5
    assert cmd1.update.get("user_decision") in (None, "")
    assert cmd1.update.get("_hitl_completed") is True

    # At or over cap -> END
    cmd2 = await fn({"user_decision": "REFINE", "iteration_count": 5})
    assert cmd2.goto == END
    assert cmd2.update.get("iteration_count") == 6
    assert cmd2.update.get("user_decision") in (None, "")
    assert cmd2.update.get("_hitl_completed") is True


@pytest.mark.asyncio
async def test_decision_router_no_decision_defaults_to_end():
    from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
    from core.workflows.default.workflow_config import WorkflowNode
    from langgraph.graph import END

    plugin = RouterNodePlugin()
    node = WorkflowNode(
        name="qa_hitl_router",
        node_type="router",
        config={
            "decision_field": "user_decision",
            "clear_latch": True,
            "default_goto": "finalize",
        },
    )
    fn = plugin.create_node_function(node)

    cmd = await fn({})
    assert cmd.goto == END
    assert cmd.update.get("user_decision") in (None, "")
    assert cmd.update.get("_hitl_completed") is True


