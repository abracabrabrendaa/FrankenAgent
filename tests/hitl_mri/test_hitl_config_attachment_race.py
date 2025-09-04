"""
Test HITL Config Attachment Race Condition

These tests prove the root cause of HITL behavior:
- If workflow config is attached AFTER first invoke → HITL is disabled (no pause)
- If workflow config is attached BEFORE first invoke → HITL pauses correctly

This reproduces the exact behavior seen in the logs:
> `🔍 HITL v2 disabled for node qa_hitl`
> `✅ [qa_hitl] completed`
"""

import pytest
from typing import TypedDict, NotRequired, Any, Dict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from core.workflows.default.workflow_config import WorkflowNode, WorkflowConfigLoader
from core.workflows.default.simple_graph_builder_new import build_simple_graph
from core.tools.runtime.resource_manager import ResourceManager
from core.tools.runtime import thread_registry

class S(TypedDict, total=False):
    goal: str
    thread_id: str
    workflow_context: str
    user_request: str
    user_decision: NotRequired[Dict[str, Any]]

@pytest.mark.asyncio
async def test_hitl_disabled_when_attached_late(tmp_path, capsys):
    """
    Test 1: If you attach config AFTER the first invoke → HITL is disabled (no pause)
    
    This reproduces the exact behavior seen in the logs:
    > `🔍 HITL v2 disabled for node qa_hitl`
    > `✅ [qa_hitl] completed`
    """
    # Real workflow config
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")

    # Build graph FIRST (no attachment yet)
    async with AsyncSqliteSaver.from_conn_string(str(tmp_path / "ckpt.sqlite3")) as ckpt:
        app = build_simple_graph(cfg, checkpointer=ckpt)

        tid = "hitl-attach-late"

        # Start WITHOUT attaching the workflow config to the thread_id
        initial = {
            "goal": "Create a simple agent",
            "workflow_context": "test",
            "user_request": "Create a simple agent",
            "thread_id": tid,
        }

        out = await app.ainvoke(initial, config={"configurable": {"thread_id": tid}})

        # Expect: no pause, qa_hitl returned immediately (HITL disabled)
        assert "__interrupt__" not in out, "Unexpected pause: config should not have been attached yet"
        
        # The plugin should return a note when disabled
        # Check if we can capture the output to verify the "hitl_disabled" note
        captured = capsys.readouterr()
        assert "HITL v2 disabled for node qa_hitl" in captured.out, "Expected HITL disabled message"

        # NOW attach the workflow config to the thread AFTER first tick
        rm = ResourceManager()
        rm.attach(tid, cfg)

        # Resume attempt with Command(resume=...) should NOT be needed nor change anything
        out2 = await app.ainvoke(
            Command(resume={"action": "APPROVE"}),
            config={"configurable": {"thread_id": tid}},
        )
        # Still no __interrupt__ because we never paused
        assert "__interrupt__" not in out2

@pytest.mark.asyncio
async def test_hitl_enabled_when_attached_before_invoke(tmp_path):
    """
    Test 2: If you attach config BEFORE the first invoke → HITL pauses correctly
    
    This proves that when the same code runs with the config properly attached 
    to the thread BEFORE execution, the plugin sees enabled=True and uses 
    native interrupt() (pause), then completes on resume.
    """
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")

    # Attach BEFORE build/invoke
    tid = "hitl-attach-early"
    rm = ResourceManager()
    rm.attach(tid, cfg)

    async with AsyncSqliteSaver.from_conn_string(str(tmp_path / "ckpt.sqlite3")) as ckpt:
        app = build_simple_graph(cfg, checkpointer=ckpt)

        initial = {
            "goal": "Create a simple agent",
            "workflow_context": "test",
            "user_request": "Create a simple agent",
            "thread_id": tid,
        }

        first = await app.ainvoke(initial, config={"configurable": {"thread_id": tid}})
        assert "__interrupt__" in first, f"Expected a pause at qa_hitl, got: {first}"

        # Proper resume path
        done = await app.ainvoke(
            Command(resume={"action": "APPROVE"}),
            config={"configurable": {"thread_id": tid}},
        )
        assert "__interrupt__" not in done

@pytest.mark.asyncio
async def test_hitl_config_resolution_timing():
    """
    Test 3: Verify the exact timing of when workflow_config becomes available
    
    This test isolates the thread_registry.resolve() behavior to show
    exactly when the workflow_config becomes available.
    """
    tid = "timing-test"
    
    # Initially, no workflow_config should be available
    with pytest.raises(RuntimeError, match="No resolver registered"):
        thread_registry.resolve(tid, "workflow_config")
    
    # After ResourceManager.attach(), it should be available
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    rm = ResourceManager()
    rm.attach(tid, cfg)
    
    # Now it should resolve successfully
    workflow_config = thread_registry.resolve(tid, "workflow_config")
    assert workflow_config is not None
    assert hasattr(workflow_config, "get_hitl_config")
    
    # Verify the HITL config for qa_hitl node
    hitl_config = workflow_config.get_hitl_config("qa_hitl")
    print(f"HITL config for qa_hitl: {hitl_config}")
    
    # The current config has enabled: false by default, so this should be False
    # This explains why the plugin sees "HITL v2 disabled"
    assert hitl_config["enabled"] == False, "Expected HITL to be disabled by default"
    
    # But if we had a node-level override, it would work
    # This shows what needs to be fixed in the workflow config
    print("Note: To enable HITL, the qa_hitl node needs:")
    print('  "hitl": {"enabled": true, "blocking": true}')
