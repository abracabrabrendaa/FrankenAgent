#!/usr/bin/env python3
import pytest


@pytest.mark.asyncio
async def test_router_refinement_aggregation_two_loops():
    # Arrange: create a decision-mode router with REFINE behavior
    from core.tools.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
    from core.workflows.default.workflow_config import WorkflowNode

    plugin = RouterNodePlugin()

    node_config = WorkflowNode(
        name="qa_hitl_router",
        node_type="router",
        config={
            "decision_field": "user_decision",
            "iteration_field": "iteration_count",
            "max_iterations": 5,
            "clear_latch": True,
            "map": {"APPROVE": "finalize", "EXIT": "finalize"},
            "refine": {
                "value": "REFINE",
                "increment_by": 1,
                "goto_under_cap": "designer",
                "goto_at_or_over_cap": "finalize",
            },
            "default_goto": "finalize",
        },
        inputs=["user_decision", "iteration_count"],
        outputs=["iteration_count"],
    )

    router = plugin.create_node_function(node_config)

    # First REFINE: start with iteration_count=1 for readability and a first note
    state1 = {
        "user_decision": "REFINE",
        "iteration_count": 1,
        "refinement_notes": "add color coding",
    }

    cmd1 = await router(state1)
    assert cmd1.goto == "designer"
    # Aggregation should create history with one item and join into refinement_notes
    assert cmd1.update["iteration_count"] == 2
    assert cmd1.update.get("refinement_history") == ["add color coding"]
    assert cmd1.update.get("refinement_notes") == "add color coding"
    # Latch cleared
    assert cmd1.update.get("user_decision", "") == ""

    # Second REFINE: provide a second note; history should grow to 2
    state2 = {
        "user_decision": "REFINE",
        "iteration_count": cmd1.update["iteration_count"],
        # Pass prior history via state to simulate LangGraph state carry-over
        "refinement_history": cmd1.update["refinement_history"],
        "refinement_notes": "add summarization",
    }

    cmd2 = await router(state2)
    assert cmd2.goto == "designer"
    assert cmd2.update["iteration_count"] == 3
    assert cmd2.update.get("refinement_history") == ["add color coding", "add summarization"]
    assert cmd2.update.get("refinement_notes") == "add color coding\n\n---\n\nadd summarization"
    assert cmd2.update.get("user_decision", "") == ""


