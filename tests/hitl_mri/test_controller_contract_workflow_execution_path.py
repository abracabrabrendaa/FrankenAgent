# tests/hitl_mri/test_controller_contract_workflow_execution_path.py
"""
This test directly tests the workflow execution path that the CLI uses:
- Bypasses the CLI runner's Unicode issues
- Tests the exact execution path: CLI Runner → LangGraph Engine Adapter → LGWorkflowRunner
- Captures ALL telemetry emissions during execution
- Proves whether workflow_end(success) is emitted on interrupt

This tests the production execution path without the CLI encoding issues.
"""

import pytest
import asyncio
from typing import Any, Dict
from core.tools.logging.core.manager import get_logger
from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.workflows.default.lg_workflow_runner import LGWorkflowRunner

@pytest.mark.asyncio
async def test_workflow_execution_path_no_end_on_interrupt(monkeypatch, tmp_path):
    """
    Test the workflow execution path that the CLI uses to catch where 
    workflow_end(success) is emitted on interrupt.
    """
    # Hook the logger to capture ALL emissions during execution
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    
    def spy_emit(event_type, **payload):
        events.append((event_type, payload))
        return orig_emit(event_type, **payload)
    
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)
    
    # Load the actual workflow configuration (same as CLI does)
    loader = WorkflowConfigLoader()
    config = loader.load_workflow("agent_creation_hitl")
    
    # Create the workflow runner (same as CLI does)
    runner = LGWorkflowRunner(
        db_path=str(tmp_path / "test_workflow.db"), 
        display_mode="silent"
    )
    
    # Prepare inputs (same as CLI does)
    inputs = {
        "goal": "Create a simple test agent",
        "workflow_context": "test",
        "user_request": "Create a simple test agent"
    }
    
    # Add timestamp if not present (same as CLI does)
    if "timestamp" not in inputs:
        from datetime import datetime, UTC
        inputs["timestamp"] = datetime.now(UTC).isoformat()
    
    thread_id = "workflow-execution-path-test"
    
    try:
        print(f"🚀 Running workflow execution path test")
        print(f"📋 Workflow: {config.name}")
        print(f"🔧 Engine: {config.engine}")
        print(f"🆔 Thread ID: {thread_id}")
        
        # Run the workflow (same as CLI does)
        result = await runner.run_workflow(
            workflow_name="agent_creation_hitl",
            inputs=inputs,
            goal=inputs.get("goal")
        )
        
        # The workflow should pause on HITL, not complete
        # Check if it's in the expected pause format
        if "__interrupt__" in result:
            print("✅ Workflow correctly paused with interrupt")
        elif "interrupt" in str(result).lower():
            print("✅ Workflow paused (interrupt detected in result)")
        else:
            print(f"⚠️  Unexpected result format: {result}")
        
        # 🔎 CRITICAL ASSERTION: No workflow_end(success) should have been emitted
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        success_events = [e for e in workflow_end_events if e[1].get("success") is True]
        
        if success_events:
            print(f"❌ SMOKING GUN: workflow_end(success) emitted during workflow execution!")
            print(f"   Events: {success_events}")
            print(f"   This explains why your workflow 'ends instead of pausing'")
            
            # Show the full context
            print(f"\n📊 All workflow_end events during execution:")
            for event_type, payload in workflow_end_events:
                print(f"   {event_type}: {payload}")
                
            assert False, f"workflow_end(success) emitted during workflow execution: {success_events}"
        else:
            print("✅ No workflow_end(success) emitted during workflow execution")
            
        # Show what events WERE emitted for debugging
        if events:
            print(f"\n📊 Total events captured during execution: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
        else:
            print("📊 No events captured during execution")
            
    except Exception as e:
        print(f"❌ Workflow execution failed: {e}")
        print(f"   This might indicate the issue is in the execution setup")
        
        # Still check if any workflow_end events were emitted before the failure
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        if workflow_end_events:
            print(f"📊 workflow_end events before failure: {workflow_end_events}")
        
        # Re-raise to fail the test
        raise

@pytest.mark.asyncio
async def test_workflow_execution_path_thread_id_consistency(monkeypatch, tmp_path):
    """
    Test that the workflow execution path maintains consistent thread IDs
    between the execution and telemetry emissions.
    """
    # Hook the logger to capture emissions
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    
    def spy_emit(event_type, **payload):
        events.append((event_type, payload))
        return orig_emit(event_type, **payload)
    
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)
    
    # Load workflow config
    loader = WorkflowConfigLoader()
    config = loader.load_workflow("agent_creation_hitl")
    
    # Create runner
    runner = LGWorkflowRunner(
        db_path=str(tmp_path / "test_workflow.db"), 
        display_mode="silent"
    )
    
    # Prepare inputs
    inputs = {
        "goal": "Thread ID consistency test",
        "workflow_context": "test",
        "user_request": "Thread ID consistency test"
    }
    
    if "timestamp" not in inputs:
        from datetime import datetime, UTC
        inputs["timestamp"] = datetime.now(UTC).isoformat()
    
    test_thread_id = "workflow-thread-id-test"
    
    try:
        print(f"🚀 Running workflow thread ID consistency test")
        print(f"📋 Workflow: {config.name}")
        print(f"🆔 Expected Thread ID: {test_thread_id}")
        
        # Run workflow
        result = await runner.run_workflow(
            workflow_name="agent_creation_hitl",
            inputs=inputs,
            goal=inputs.get("goal")
        )
        
        # Extract thread IDs from emissions
        emitted_tids = [p.get("thread_id") for (et,p) in events if "thread_id" in p]
        
        # Check for thread ID consistency
        if emitted_tids:
            print(f"📊 Thread IDs in emissions: {set(emitted_tids)}")
            print(f"📊 Expected thread ID: {test_thread_id}")
            
            # Look for mismatched thread IDs
            bad = [x for x in emitted_tids if x and x != test_thread_id]
            if bad:
                print(f"❌ Thread ID mismatch detected!")
                print(f"   Expected: {test_thread_id}")
                print(f"   Found: {set(emitted_tids)}")
                assert False, f"Thread ID mismatch in workflow execution. Expected:{test_thread_id}, Found:{set(emitted_tids)}"
            else:
                print("✅ Thread ID consistency maintained during workflow execution")
        else:
            print("📊 No thread_id fields found in emissions")
            
        # Show all events for debugging
        if events:
            print(f"\n📊 Total events captured: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
                
    except Exception as e:
        print(f"❌ Workflow thread ID test failed: {e}")
        raise

