#!/usr/bin/env python3
"""
Debug Workflow State Flow Test
Wraps the actual workflow execution to track state corruption
"""

import asyncio
import sys
import os
from typing import Dict, Any, Optional, List

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.workflows.default.workflow_executor import WorkflowExecutor
from core.workflows.default.workflow_config import WorkflowConfigLoader

def print_state_snapshot(state_name: str, state: Dict[str, Any], focus_keys: Optional[List[str]] = None):
    """Print state snapshot with focus on specific keys"""
    print(f"\n📊 {state_name}:")
    if focus_keys:
        for key in focus_keys:
            if key in state:
                value = state[key]
                if isinstance(value, str):
                    if len(value) > 200:
                        print(f"  {key}: {value[:200]}...")
                    else:
                        print(f"  {key}: {value}")
                else:
                    print(f"  {key}: {str(value)[:200]}...")
            else:
                print(f"  {key}: NOT FOUND")
    else:
        print(f"  Keys: {list(state.keys())}")

async def test_workflow_state_flow():
    """Test workflow execution with state tracking"""
    
    print("🔍 DEBUGGING WORKFLOW STATE FLOW")
    print("=" * 60)
    
    # Initialize workflow components
    config_loader = WorkflowConfigLoader()
    
    
    # Create workflow executor
    workflow_name = "agent_creation_with_hitl_advanced"
    executor = WorkflowExecutor(config_loader)
    
    print(f"✅ Created workflow executor for: {workflow_name}")
    
    # Initial state
    initial_state = {
        "goal": "Create an agent that plans vacations",
        "user_request": "Create an agent that plans vacations",
        "workflow_context": {}
    }
    
    print_state_snapshot("INITIAL STATE", initial_state, ["goal", "user_request", "workflow_context"])
    
    # Track state through iterations
    iteration = 0
    state = initial_state  # Initialize state variable
    async for state in executor.execute_workflow(workflow_name, initial_state):
        iteration += 1
        print(f"\n🔄 ITERATION {iteration}")
        print("-" * 40)
        
        # Print key state fields
        print_state_snapshot(f"ITERATION {iteration} STATE", state, [
            "goal", 
            "user_request", 
            "workflow_context",
            "agent_spec",
            "code",
            "verdict",
            "reason"
        ])
        
        # Check if we have agent outputs
        if "agent_spec" in state:
            print(f"📋 Agent Spec Length: {len(str(state['agent_spec']))}")
            if "scrapegraph" in str(state['agent_spec']):
                print("✅ SCRAPEGRAPH FOUND IN AGENT_SPEC")
            else:
                print("❌ NO SCRAPEGRAPH IN AGENT_SPEC")
        
        if "code" in state:
            print(f"💻 Code Length: {len(str(state['code']))}")
            if "scrapegraph" in str(state['code']):
                print("✅ SCRAPEGRAPH FOUND IN CODE")
            else:
                print("❌ NO SCRAPEGRAPH IN CODE")
        
        # Stop after a few iterations to avoid infinite loops
        if iteration >= 10:
            print("\n🛑 Stopping after 10 iterations")
            break
    
    print("\n🎯 FINAL STATE ANALYSIS")
    print("=" * 40)
    
    # Check final state
    if "agent_spec" in state:
        final_spec = str(state['agent_spec'])
        if "scrapegraph" in final_spec:
            print("✅ FINAL RESULT: Scrapegraph included")
        else:
            print("❌ FINAL RESULT: Scrapegraph missing")
        
        # Show the actual tools section
        if "tools:" in final_spec:
            tools_start = final_spec.find("tools:")
            tools_end = final_spec.find("\n", tools_start + 10)
            if tools_end == -1:
                tools_end = len(final_spec)
            tools_section = final_spec[tools_start:tools_end]
            print(f"🔧 Tools Section: {tools_section}")

if __name__ == "__main__":
    asyncio.run(test_workflow_state_flow()) 