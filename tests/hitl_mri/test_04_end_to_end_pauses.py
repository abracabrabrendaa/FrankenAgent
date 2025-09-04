import pytest
from langgraph.errors import GraphInterrupt
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.workflows.default.simple_graph_builder_new import build_simple_graph
from core.tools.runtime.resource_manager import ResourceManager

@pytest.mark.asyncio
async def test_end_to_end_hitl_node_pauses(tmp_path, monkeypatch):
    """Test that the full workflow pauses at the HITL node when enabled."""
    # Force HITL enable at the workflow-config level if your plugin reads from it:
    from core.tools.runtime import thread_registry

    class WF(object):
        def get_hitl_config(self, node_name: str):
            if node_name == "qa_hitl":
                return {"enabled": True, "blocking": True}
            return {}
    
    # Store original resolve function
    original_resolve = thread_registry.resolve
    
    def fake_resolve(thread_id, key):
        if key == "workflow_config":
            return WF()
        # Let other keys pass through to original resolver
        return original_resolve(thread_id, key)

    monkeypatch.setattr(thread_registry, "resolve", fake_resolve)

    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")

    async with AsyncSqliteSaver.from_conn_string(str(tmp_path / "ckpt.sqlite3")) as ckpt:
        app = build_simple_graph(cfg, checkpointer=ckpt)

        tid = "e2e-hitl"
        
        # Bootstrap the workflow using ResourceManager
        resource_manager = ResourceManager()
        resource_manager.attach(tid, cfg)
        
        # Set up initial state with thread_id and required fields
        initial_state = {
            "goal": "Create a simple agent", 
            "iteration_count": 0,
            "thread_id": tid,  # Add thread_id to state
            "workflow_context": "test",  # Add required workflow_context
            "user_request": "Create a simple agent"  # Add required user_request
        }
        
        print(f"🔍 Starting workflow with state: {initial_state}")
        
        # Expect pause at qa_hitl (after designer -> coder -> qa nodes complete)
        try:
            result = await app.ainvoke(initial_state, config={"configurable": {"thread_id": tid}})
            print(f"🔍 Workflow completed without interruption! Result: {result}")
            
            # Check if we got an interrupt result
            if "__interrupt__" in result:
                print(f"✅ Got expected __interrupt__ result - workflow paused correctly")
                print(f"🔍 Interrupt data: {result['__interrupt__']}")
            else:
                pytest.fail("Expected __interrupt__ result but workflow completed normally")
                
        except Exception as e:
            print(f"🔍 Workflow raised exception: {type(e).__name__}: {e}")
            if isinstance(e, GraphInterrupt):
                print(f"✅ Got expected GraphInterrupt: {e}")
            else:
                print(f"❌ Got unexpected exception type: {type(e).__name__}")
                raise

        # Resume and expect completion
        print(f"🔍 About to resume workflow...")
        out = await app.ainvoke(
            Command(resume={"action": "APPROVE"}),
            config={"configurable": {"thread_id": tid}}
        )
        print(f"🔍 Resume completed with result: {out}")
        assert isinstance(out, dict)
        print(f"✅ Resume completed successfully")
