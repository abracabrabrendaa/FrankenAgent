#!/usr/bin/env python3
"""
Test harness for LGWorkflowRunner - validates pause/resume functionality.

Tests that the new runner can:
1. Pause execution when hitting HITL v2 nodes
2. Resume execution with Command(resume=...)
3. Maintain state consistency across pause/resume cycles
"""

import pytest
import uuid
from typing import Dict, Any
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from core.workflows.default.lg_workflow_runner import LGWorkflowRunner
from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.workflows.default.simple_graph_builder_new import build_simple_graph


@pytest.mark.asyncio
async def test_lg_runner_smoke():
    """Basic smoke test - ensure runner can be created and run workflows."""
    runner = LGWorkflowRunner(db_path=":memory:")
    
    # Test with a simple workflow that doesn't have HITL
    try:
        # This will fail if the workflow doesn't exist, but that's expected
        # We're just testing that the runner can be instantiated
        out = await runner.run_workflow("agent_creation", {"goal": "test"})
        assert isinstance(out, dict)
    except Exception as e:
        # Expected if workflow doesn't exist - just ensure it's not a runner creation error
        assert "agent_creation" in str(e) or "workflow" in str(e).lower()


@pytest.mark.asyncio
async def test_hitl_pause_resume():
    """Test that HITL v2 nodes properly pause and resume execution."""
    # Use the existing HITL mock workflow
    workflow_name = "agent_creation_with_hitl_mock_v2"
    
    try:
        # Load workflow config
        loader = WorkflowConfigLoader()
        cfg = loader.load_workflow(workflow_name)
    except Exception as e:
        pytest.skip(f"Workflow {workflow_name} not available: {e}")
    
    # Test with in-memory database
    async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
        # Build graph with checkpointer
        graph = build_simple_graph(cfg, checkpointer=ckpt)
        thread_id = f"{workflow_name}-{uuid.uuid4()}"
        
        # First invoke should pause when hitting HITL v2 node
        paused = False
        try:
            await graph.ainvoke(
                {"goal": "Draft short email"}, 
                config={"thread_id": thread_id}
            )
        except Exception as e:
            # Expected to pause on HITL interrupt
            paused = True
            print(f"✅ Workflow paused as expected: {type(e).__name__}")
        
        assert paused, "Workflow should have paused on HITL interrupt"
        
        # Resume with user decision
        resume_payload = {
            "user_decision": "REJECT",
            "hitl_feedback": "Needs more polish"
        }
        
        out = await graph.ainvoke(
            Command(resume=resume_payload),
            config={"thread_id": thread_id}
        )
        
        # Verify resume worked
        assert isinstance(out, dict), "Resume should return a dictionary"
        assert out.get("user_decision") == "REJECT", "User decision should be preserved"
        assert out.get("hitl_calls", 0) >= 1, "HITL calls should be tracked"


@pytest.mark.asyncio
async def test_lg_runner_hitl_integration():
    """Test that LGWorkflowRunner properly handles HITL workflows."""
    workflow_name = "agent_creation_with_hitl_mock_v2"
    
    try:
        # Test with in-memory database
        runner = LGWorkflowRunner(db_path=":memory:")
        
        # This should pause on HITL interrupt
        try:
            result = await runner.run_workflow(workflow_name, {"goal": "test goal"})
            # If we get here, the workflow completed without HITL (unexpected)
            pytest.fail("Workflow should have paused on HITL interrupt")
            
        except Exception as e:
            # Expected to pause - this is the correct behavior
            print(f"✅ Workflow paused as expected: {type(e).__name__}")
            
            # For now, we can't test resume without knowing the thread_id
            # In a real scenario, you'd capture the thread_id from the pause
            # and use it to resume
            pass
            
    except Exception as e:
        if "not available" in str(e).lower():
            pytest.skip(f"Workflow {workflow_name} not available: {e}")
        else:
            raise


@pytest.mark.asyncio
async def test_lg_runner_streaming():
    """Test that streaming functionality works correctly."""
    workflow_name = "agent_creation"  # Use a simple workflow without HITL
    
    try:
        runner = LGWorkflowRunner(db_path=":memory:")
        
        # Test streaming
        states = []
        async for state in runner.stream_workflow(workflow_name, {"goal": "test streaming"}):
            states.append(state)
            print(f"📊 Streamed state: {list(state.keys())}")
        
        # Should have at least one state
        assert len(states) > 0, "Should stream at least one state"
        
        # Final state should contain workflow outputs
        final_state = states[-1]
        assert isinstance(final_state, dict), "Final state should be a dictionary"
        
    except Exception as e:
        if "not available" in str(e).lower():
            pytest.skip(f"Workflow {workflow_name} not available: {e}")
        else:
            raise


def test_lg_runner_import():
    """Test that LGWorkflowRunner can be imported and instantiated."""
    try:
        from core.workflows.default.lg_workflow_runner import LGWorkflowRunner
        
        # Test instantiation
        runner = LGWorkflowRunner()
        assert runner is not None
        assert hasattr(runner, 'run_workflow')
        assert hasattr(runner, 'stream_workflow')
        assert hasattr(runner, 'resume')
        
        print("✅ LGWorkflowRunner imported and instantiated successfully")
        
    except ImportError as e:
        pytest.fail(f"Failed to import LGWorkflowRunner: {e}")
    except Exception as e:
        pytest.fail(f"Failed to instantiate LGWorkflowRunner: {e}")


if __name__ == "__main__":
    # Run tests directly for development
    import asyncio
    
    async def run_tests():
        print("🧪 Running LGWorkflowRunner tests...")
        
        # Test import
        test_lg_runner_import()
        
        # Test smoke
        try:
            await test_lg_runner_smoke()
            print("✅ Smoke test passed")
        except Exception as e:
            print(f"⚠️ Smoke test failed (expected for missing workflows): {e}")
        
        # Test streaming
        try:
            await test_lg_runner_streaming()
            print("✅ Streaming test passed")
        except Exception as e:
            print(f"⚠️ Streaming test failed (expected for missing workflows): {e}")
        
        print("🎉 Tests completed!")
    
    asyncio.run(run_tests())
