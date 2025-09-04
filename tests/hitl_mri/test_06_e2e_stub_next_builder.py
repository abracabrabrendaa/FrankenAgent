"""
Test C - E2E with real workflow configuration but stubbed next node

This test uses the actual agent_creation_hitl workflow configuration
but overrides the create_agent_file node to avoid registry/tool failures.
This proves the workflow integration works correctly.
"""

import pytest
from typing import TypedDict, NotRequired, Dict, Any
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.workflows.default.simple_graph_builder_new import build_simple_graph
from core.tools.runtime import thread_registry
from core.tools.runtime.resource_manager import ResourceManager


class TestState(TypedDict, total=False):
    goal: str
    thread_id: str
    user_request: str
    agent_spec: NotRequired[Dict[str, Any]]
    code: NotRequired[str]
    metadata: NotRequired[Dict[str, Any]]
    verdict: NotRequired[str]
    user_decision: NotRequired[Dict[str, Any]]
    after_stub: NotRequired[bool]


def fake_resolve(thread_id, key):
    """Mock thread registry resolver that handles both workflow_config and agent resolution"""
    if key == "workflow_config":
        class WF:
            def get_hitl_config(self, node_name: str):
                return {"enabled": True, "blocking": True}
        return WF()
    elif key.startswith("agent."):
        # Return a mock agent for testing
        agent_name = key.split(".", 1)[1]
        class MockAgent:
            def __init__(self, name):
                self.name = name
            async def execute(self, inputs):
                # Return mock outputs based on agent type
                if "designer" in self.name:
                    return {
                        "agent_spec": f"Mock {self.name} agent specification",
                        "goal": inputs.get("goal", "default goal"),
                        "iteration_count": inputs.get("iteration_count", 0),
                        "iteration_log": f"Mock {self.name} iteration log",
                        f"{self.name}agent_v2_metadata": {"status": "completed"}
                    }
                elif "coder" in self.name:
                    return {
                        "code": f"Mock {self.name} code output",
                        "metadata": {"language": "python", "framework": "mock"},
                        "goal": inputs.get("goal", "default goal"),
                        "iteration_count": inputs.get("iteration_count", 0),
                        f"{self.name}agent_v2_metadata": {"status": "completed"}
                    }
                elif "qa" in self.name:
                    return {
                        "verdict": "PASS",
                        "reason": "Mock QA passed",
                        "issues": [],
                        "suggestions": ["Mock suggestion"],
                        "agent_feedback": {"quality": "high"},
                        "qa_metadata": {"status": "completed"},
                        "qa_agent_v2_output": "Mock QA output",
                        "qa_agent_v2_metadata": {"status": "completed"},
                        "qa_agent_v2_artifacts": []
                    }
                else:
                    return {"mock_output": f"Mock {self.name} output"}
        return MockAgent(agent_name)
    raise KeyError(key)


@pytest.mark.asyncio
async def test_c_e2e_stub_next_via_builder(tmp_path, monkeypatch):
    """
    Test C: End-to-end with real workflow config but stubbed next node
    
    This test loads the actual agent_creation_hitl workflow configuration
    but overrides the create_agent_file node to avoid registry/tool failures.
    This proves the workflow integration works correctly.
    """
    # Force workflow-level HITL on
    original = getattr(thread_registry, 'resolve', None)
    thread_registry.resolve = fake_resolve
    
    try:
        # Load the real workflow configuration
        cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
        
        # Create a stub for the node AFTER qa_hitl
        async def create_agent_file_stub(state, config=None, runtime=None):
            """Stub for create_agent_file node to avoid registry/tool failures"""
            print("🔍 create_agent_file_stub executing...")
            return {
                **state,
                "file_path": "/tmp/stubbed_agent.py",
                "registration_status": "stubbed",
                "agent_name": "stubbed_agent",
                "version": "v1.0.0"
            }
        
        # Override the create_agent_file node
        overrides = {"create_agent_file": create_agent_file_stub}
        
        # Use a real file path for the checkpoint to avoid memory-only issues
        checkpoint_path = tmp_path / "ckpt.sqlite3"
        
        async with AsyncSqliteSaver.from_conn_string(str(checkpoint_path)) as ckpt:
            # Build the graph with our override
            app = build_simple_graph(cfg, checkpointer=ckpt, node_overrides=overrides)
            tid = "builder-stub-test"
            
            # Bootstrap the workflow using ResourceManager (like test_04)
            resource_manager = ResourceManager()
            resource_manager.attach(tid, cfg)
            
            # Set up initial state with thread_id and required fields
            initial_state = {
                "goal": "Create a simple agent", 
                "iteration_count": 0,
                "thread_id": tid,  # Add thread_id to state
                "workflow_context": "test",  # Add required workflow_context
                "user_request": "Create a simple agent",  # Add required user_request
                "refinement_notes": ""  # Add missing refinement_notes field
            }
            
            print(f"🔍 Starting workflow with state: {initial_state}")
            
            # First invoke should pause at qa_hitl
            print("🔍 Starting workflow with real config...")
            first = await app.ainvoke(
                initial_state,
                config={"configurable": {"thread_id": tid}}
            )
            
            # Verify we got an interrupt result
            assert "__interrupt__" in first, f"Expected __interrupt__ pause, got: {first}"
            interrupt_data = first["__interrupt__"][0]
            assert interrupt_data.value["type"] == "hitl_review", "Expected HITL review interrupt"
            print("✅ Test C1: Workflow correctly paused at HITL using real config")
            
            # Resume with Command(resume={"action":"APPROVE"})
            print("🔍 Resuming workflow with APPROVE decision...")
            out = await app.ainvoke(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": tid}}
            )
            
            # Verify workflow completed successfully
            assert "__interrupt__" not in out, f"Resume should not pause again, got: {out}"
            
            # Verify the stubbed node executed and set expected fields
            assert out.get("file_path") == "/tmp/stubbed_agent.py", "Stubbed node should set file_path"
            assert out.get("registration_status") == "stubbed", "Stubbed node should set registration_status"
            assert out.get("agent_name") == "stubbed_agent", "Stubbed node should set agent_name"
            assert out.get("version") == "v1.0.0", "Stubbed node should set version"
            
            # Verify no registry errors occurred
            assert "error" not in out, "Should not have registry errors"
            assert "exception" not in out, "Should not have exceptions"
            
            print("✅ Test C2: Resume completed successfully - stubbed next node ran without registry errors")
            print("✅ Test C: End-to-end workflow with real config and stubbed next node works correctly")
            
    finally:
        # Restore original resolver
        if original:
            thread_registry.resolve = original
        elif hasattr(thread_registry, 'resolve'):
            delattr(thread_registry, 'resolve')
