#!/usr/bin/env python3
"""
Debug Real Workflow Execution
Runs the actual workflow to compare with simulation and find state corruption
"""

import asyncio
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.workflows.default.workflow_executor import WorkflowExecutor
from core.workflows.default.workflow_config import WorkflowConfigLoader


async def test_real_workflow():
    """Test the actual workflow execution to find state corruption"""
    
    print("🔍 DEBUGGING REAL WORKFLOW EXECUTION")
    print("=" * 60)
    
    # Initialize workflow components
    config_loader = WorkflowConfigLoader()
        
    executor = WorkflowExecutor(config_loader)
    
    print("✅ Initialized workflow executor")
    
    # Test inputs
    inputs = {
        "user_request": "Create an agent that plans vacations",
        "goal": "Create an agent that plans vacations"
    }
    
    print(f"\n📤 WORKFLOW INPUTS:")
    for key, value in inputs.items():
        print(f"  {key}: {value}")
    
    # Track state at each step
    states = []
    
    print(f"\n🔄 EXECUTING REAL WORKFLOW")
    print("-" * 40)
    
    try:
        # Execute the workflow and capture each state
        async for state in executor.execute_workflow("agent_creation_with_hitl_advanced", inputs, goal=inputs["goal"]):
            states.append(state.copy())
            
            # Check if this is a designer node execution
            if "designeragent_v2_output" in state:
                print(f"\n📊 DESIGNER NODE STATE (Iteration {state.get('iteration_count', 'unknown')}):")
                print(f"  user_request: {state.get('user_request', 'MISSING')[:100]}...")
                print(f"  goal: {state.get('goal', 'MISSING')[:100]}...")
                print(f"  workflow_context: {state.get('workflow_context', 'MISSING')[:100]}...")
                
                designer_output = state.get("designeragent_v2_output", "")
                has_scrapegraph = 'scrapegraph' in designer_output.lower()
                print(f"  Output contains scrapegraph: {has_scrapegraph}")
                
                if has_scrapegraph:
                    print("  ✅ SUCCESS: Scrapegraph found in output!")
                else:
                    print("  ❌ FAILURE: Scrapegraph missing from output!")
                    
                    # Check if refinement was supposed to be applied
                    if "REFINEMENT" in state.get("user_request", ""):
                        print("  🔍 ISSUE: Refinement in user_request but scrapegraph missing!")
                    else:
                        print("  🔍 NOTE: No refinement in user_request")
            
            # Check if this is a refine node execution
            if "refinement_feedback" in state:
                print(f"\n📊 REFINE NODE STATE:")
                print(f"  refinement_feedback: {state.get('refinement_feedback', 'MISSING')}")
                print(f"  refinement_mode: {state.get('refinement_mode', 'MISSING')}")
                print(f"  user_request after refine: {state.get('user_request', 'MISSING')[:100]}...")
        
        print(f"\n📋 WORKFLOW COMPLETED")
        print(f"  Total states captured: {len(states)}")
        
        # Analyze the states
        print(f"\n📊 STATE ANALYSIS")
        print("-" * 40)
        
        # Find states with refinements
        refined_states = [s for s in states if "REFINEMENT" in s.get("user_request", "")]
        print(f"  States with refinements: {len(refined_states)}")
        
        # Find states with scrapegraph in output
        scrapegraph_states = [s for s in states if "designeragent_v2_output" in s and 'scrapegraph' in s.get("designeragent_v2_output", "").lower()]
        print(f"  States with scrapegraph in output: {len(scrapegraph_states)}")
        
        # Check for inconsistencies
        if len(refined_states) > 0 and len(scrapegraph_states) == 0:
            print("  ❌ ISSUE: Refinements present but no scrapegraph in any output!")
        elif len(refined_states) > 0 and len(scrapegraph_states) > 0:
            print("  ✅ SUCCESS: Refinements and scrapegraph both present!")
        else:
            print("  🔍 NOTE: No refinements found in workflow execution")
        
        # Show state evolution
        print(f"\n📊 STATE EVOLUTION")
        print("-" * 40)
        
        for i, state in enumerate(states):
            print(f"  State {i+1}:")
            print(f"    user_request: {state.get('user_request', 'MISSING')[:50]}...")
            print(f"    iteration_count: {state.get('iteration_count', 'unknown')}")
            
            if "designeragent_v2_output" in state:
                output = state.get("designeragent_v2_output", "")
                has_scrapegraph = 'scrapegraph' in output.lower()
                print(f"    designer_output_has_scrapegraph: {has_scrapegraph}")
            
            if "refinement_feedback" in state:
                print(f"    refinement_feedback: {state.get('refinement_feedback', 'MISSING')}")
        
    except Exception as e:
        print(f"❌ ERROR during workflow execution: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("🏁 REAL WORKFLOW DEBUGGING COMPLETE")

if __name__ == "__main__":
    asyncio.run(test_real_workflow()) 