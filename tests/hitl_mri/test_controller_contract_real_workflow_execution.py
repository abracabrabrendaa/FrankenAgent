# tests/hitl_mri/test_controller_contract_real_workflow_execution.py
"""
This test runs through the ACTUAL workflow execution path to catch the smoking gun:
- Uses your real workflow runner
- Runs the real agent_creation_hitl workflow  
- Captures ALL telemetry emissions during execution
- Proves whether workflow_end(success) is emitted on interrupt

If this fails, we've found the exact point where your controller is treating
interrupts as successful completions.
"""

import pytest
from typing import Any, Dict
from core.tools.logging.core.manager import get_logger
from core.workflows.default.lg_workflow_runner import LGWorkflowRunner

@pytest.mark.asyncio
async def test_real_workflow_execution_no_end_on_interrupt(monkeypatch, tmp_path):
    """
    Run the REAL agent_creation_hitl workflow through your controller
    and verify no workflow_end(success) is emitted when it pauses.
    """
    # Hook the logger to capture ALL emissions during execution
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    
    def spy_emit(*args, **payload):
        # Handle both patterns: emit("event_type", **payload) and emit(**payload)
        if args and isinstance(args[0], str):
            # First pattern: event_type as positional argument
            event_type = args[0]
            events.append((event_type, payload.copy()))
            return orig_emit(event_type, **payload)
        else:
            # Second pattern: event_type in payload
            event_type = payload.get("event_type")
            events.append((event_type, payload.copy()))
            return orig_emit(**payload)
    
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)
    
    # Create the real workflow runner
    runner = LGWorkflowRunner(
        db_path=str(tmp_path / "test_workflow.db"), 
        display_mode="silent"
    )
    
    thread_id = "real-workflow-test-interrupt"
    
    try:
        # Run the workflow - it should pause on HITL
        result = await runner.run_workflow(
            workflow_name="agent_creation_hitl",
            inputs={
                "goal": "Create a simple test agent",
                "workflow_context": "test",
                "user_request": "Create a simple test agent"
            },
            thread_id=thread_id
        )
        
        # The workflow should pause, not complete
        # Check if it's in the expected pause format
        if "__interrupt__" in result:
            print("✅ Workflow correctly paused with interrupt")
        elif "interrupt" in str(result).lower():
            print("✅ Workflow paused (interrupt detected in result)")
        else:
            print(f"⚠️  Unexpected result format: {result}")
        
        # 🔍 DEBUG: Show ALL captured events for analysis
        print(f"\n🔍 DEBUG: All captured events ({len(events)} total):")
        for i, (event_type, payload) in enumerate(events):
            print(f"  {i+1:2d}. {event_type}: {payload}")
        
        # 🔎 CRITICAL ASSERTION: No workflow_end(success) should have been emitted
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        success_events = [e for e in workflow_end_events if e[1].get("success") is True]
        
        print(f"\n🔍 DEBUG: Event analysis:")
        print(f"   Total events: {len(events)}")
        print(f"   workflow_end events: {len(workflow_end_events)}")
        print(f"   workflow_end(success) events: {len(success_events)}")
        
        if success_events:
            print(f"❌ SMOKING GUN: workflow_end(success) emitted on interrupt!")
            print(f"   Events: {success_events}")
            print(f"   This explains why your workflow 'ends instead of pausing'")
            
            # Show the full context
            print(f"\n📊 All workflow_end events during execution:")
            for event_type, payload in workflow_end_events:
                print(f"   {event_type}: {payload}")
                
            assert False, f"workflow_end(success) emitted on interrupt: {success_events}"
        else:
            print("✅ No workflow_end(success) emitted on interrupt")
            
        # Show what events WERE emitted for debugging
        if events:
            print(f"\n📊 Total events captured: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
        else:
            print("📊 No events captured during execution")
            
    except Exception as e:
        # If the workflow execution fails, that's also useful information
        print(f"⚠️  Workflow execution failed: {e}")
        print(f"   This might indicate the issue is in the execution setup")
        
        # Still check if any workflow_end events were emitted before the failure
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        if workflow_end_events:
            print(f"📊 workflow_end events before failure: {workflow_end_events}")
        
        # Re-raise to fail the test
        raise
