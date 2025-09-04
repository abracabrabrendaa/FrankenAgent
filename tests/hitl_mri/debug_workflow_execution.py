#!/usr/bin/env python3
"""
Debug script to understand workflow execution and HITL node behavior
"""

import asyncio
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

async def debug_workflow_execution():
    """Debug the workflow execution to see what's happening"""
    
    try:
        from core.workflows.default.lg_workflow_runner import LGWorkflowRunner
        print("✅ Imported LGWorkflowRunner")
        
        # Create runner
        runner = LGWorkflowRunner('.test_debug.sqlite3', 'silent')
        print("✅ Created runner")
        
        # Check workflow config
        from core.workflows.default.workflow_config import WorkflowConfigLoader
        loader = WorkflowConfigLoader()
        config = loader.load_workflow('agent_creation_hitl')
        print(f"✅ Loaded workflow config: {config.name}")
        print(f"   Nodes: {[n.name for n in config.iter_nodes()]}")
        print(f"   Engine: {config.engine}")
        
        # Try to run the workflow
        print("\n🔍 Attempting to run workflow...")
        try:
            result = await runner.run_workflow(
                "agent_creation_hitl",
                {"goal": "Create a simple test agent"},
                thread_id="debug-test-123"
            )
            print(f"✅ Workflow completed: {result}")
        except Exception as e:
            print(f"❌ Workflow failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Try streaming
        print("\n🔍 Attempting to stream workflow...")
        try:
            events = []
            async for state in runner.stream_workflow(
                "agent_creation_hitl",
                {"goal": "Create a simple test agent"},
                thread_id="debug-stream-456"
            ):
                events.append(state)
                print(f"   Event: {state}")
                if len(events) > 10:  # Limit to prevent infinite loops
                    print("   ... stopping after 10 events")
                    break
            
            print(f"✅ Streaming completed: {len(events)} events")
            
        except Exception as e:
            print(f"❌ Streaming failed: {e}")
            import traceback
            traceback.print_exc()
            
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_workflow_execution())
