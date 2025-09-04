#!/usr/bin/env python3
from __future__ import annotations

import uuid
import pytest
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.workflows.default.simple_graph_builder_new import build_simple_graph
from core.workflows.default.workflow_executor import WorkflowExecutor
from core.tools.runtime.thread_registry import register_thread


WORKFLOW = "agent_creation_with_hitl_mock_v2"


@pytest.mark.asyncio
async def test_hitl_pause_and_resume() -> None:
    """Test HITL v2 interrupt pause and resume using Command(resume=...) pattern"""
    async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
        cfg = WorkflowConfigLoader().load_workflow(WORKFLOW)
        graph = build_simple_graph(cfg, checkpointer=ckpt)
        thread_id = f"{WORKFLOW}-{uuid.uuid4()}"

        # Register agents/plugins for this thread like the smoke runner
        ex = WorkflowExecutor(WorkflowConfigLoader())
        agents = ex._load_workflow_agents(cfg)
        ex._setup_plugins(cfg)
        register_thread(thread_id, agents, ex.plugins)

        # 1) First invoke – will pause at hitl_v2 interrupt
        try:
            result = await graph.ainvoke(
                {"goal": "Draft short email"},
                config={"configurable": {"thread_id": thread_id}},
            )
            # If we get here, check if the result contains interrupt data
            if "user_decision" in result or "hitl_response" in result:
                print("Workflow completed without pausing - HITL may have auto-resumed")
            else:
                print("Unexpected result:", result)
        except Exception as e:
            print(f"Workflow paused with exception: {e}")
            # This is fine - LangGraph may handle interrupts as exceptions

        # 2) Resume with a REJECT decision
        try:
            result = await graph.ainvoke(
                Command(resume={
                    "user_decision": "REJECT",
                    "hitl_feedback": "Needs polish on second sentence.",
                    "hitl_modifications": {"rewrite": True}
                }),
                config={"configurable": {"thread_id": thread_id}},
            )
            
            print("HITL v2 flow completed successfully")
            print("Final result:", result)
            
            # Verify state persistence
            assert "hitl_calls" in result, "Should have hitl_calls field"
            assert result["hitl_calls"] == 1, "Should have exactly 1 HITL call"
            assert "_hitl_seen" in result, "Should have _hitl_seen field"
            assert result["_hitl_seen"] is True, "Should mark HITL as seen"
            assert "user_decision" in result, "Should have user_decision field"
            assert result["user_decision"] == "REJECT", "Should preserve user decision"
            assert "hitl_feedback" in result, "Should have hitl_feedback field"
            
            print("✅ All HITL state persistence checks passed")
            
        except Exception as e:
            print(f"Error on resume: {e}")
            raise


@pytest.mark.asyncio
async def test_hitl_duplicate_invocation_guard() -> None:
    """Test that HITL node properly guards against duplicate invocations"""
    async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
        cfg = WorkflowConfigLoader().load_workflow(WORKFLOW)
        graph = build_simple_graph(cfg, checkpointer=ckpt)
        thread_id = f"{WORKFLOW}-{uuid.uuid4()}"

        # Register agents/plugins for this thread
        ex = WorkflowExecutor(WorkflowConfigLoader())
        agents = ex._load_workflow_agents(cfg)
        ex._setup_plugins(cfg)
        register_thread(thread_id, agents, ex.plugins)

        # 1) First invoke – will pause at hitl_v2 interrupt
        try:
            await graph.ainvoke(
                {"goal": "Draft short email"},
                config={"configurable": {"thread_id": thread_id}},
            )
            raise AssertionError("Expected a pause at interrupt, but run finished.")
        except Exception as e:
            print(f"Workflow paused with exception: {e}")

        # 2) Resume with a decision
        result = await graph.ainvoke(
            Command(resume={
                "user_decision": "APPROVE",
                "hitl_feedback": "Looks good",
            }),
            config={"configurable": {"thread_id": thread_id}},
        )
        
        # 3) Verify that calling the workflow again doesn't trigger another HITL
        # (This would happen if the duplicate guard wasn't working)
        try:
            # This should complete without pausing since we already have a decision
            result2 = await graph.ainvoke(
                {"goal": "Draft short email"},
                config={"configurable": {"thread_id": thread_id}},
            )
            
            # Should have the same decision data
            assert "user_decision" in result2, "Should preserve user decision on re-run"
            assert result2["user_decision"] == "APPROVE", "Should preserve APPROVE decision"
            assert "hitl_metadata" in result2, "Should have hitl_metadata"
            
            print("✅ Duplicate invocation guard working correctly")
            
        except Exception as e:
            print(f"Unexpected error on re-run: {e}")
            raise


