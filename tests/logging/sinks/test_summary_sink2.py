#!/usr/bin/env python3
"""
Test script to verify SummarySink event emission
"""

def test_summary_sink_emission():
    """Test that SummarySink can emit workflow_summary events"""
    
    # Set up mock logger BEFORE importing SummarySink
    captured_events = []  # Track ALL events, not just the last one
    
    def mock_emit(event, **kwargs):
        event_data = {"type": event, **kwargs}
        captured_events.append(event_data)
        print(f"✅ Event emitted: {event}")
        if event == "workflow_summary":
            print(f"   📊 WORKFLOW_SUMMARY captured: {event_data.get('workflow_name')}")
        elif event == "debug":
            print(f"   🐛 DEBUG captured: {event_data.get('message', '')[:50]}...")
    
    # Mock the get_logger function itself so all calls return our mocked logger
    from core.tools.logging.core.manager import get_logger as original_get_logger
    original_emit = None
    
    def mock_get_logger():
        nonlocal original_emit
        logger = original_get_logger()
        if original_emit is None:
            original_emit = logger.emit
            logger.emit = mock_emit
        return logger
    
    # Replace the get_logger function in the module
    import core.tools.logging.core.manager
    core.tools.logging.core.manager.get_logger = mock_get_logger
    
    try:
        # Now import and create SummarySink (it will use our mocked get_logger)
        from core.tools.logging.sinks.summary_sink import SummarySink
        
        # Create sink instance
        sink = SummarySink()
        print("✅ SummarySink created successfully")
        
        # Test workflow start event
        workflow_start_event = {
            "type": "workflow_start",
            "workflow_name": "test_workflow",
            "goal": "Test summary generation",
            "node_count": 3
        }
        sink.handle(workflow_start_event)
        print("✅ Workflow start event handled")
        
        # Test agent run events
        agent_run_event = {
            "type": "agent_run",
            "agent_name": "test_agent",
            "task": "Test task",
            "success": True,
            "duration_ms": 1000,
            "tokens_prompt": 50,
            "tokens_completion": 25,
            "cost_estimate": 0.001,
            "model": "gpt-4"
        }
        sink.handle(agent_run_event)
        print("✅ Agent run event handled")
        
        # Test workflow end event (this should trigger summary emission)
        workflow_end_event = {
            "type": "workflow_end",
            "workflow_name": "test_workflow",
            "success": True,
            "duration_ms": 2000
        }
        
        # Handle workflow end (should emit workflow_summary)
        sink.handle(workflow_end_event)
        
        # Check ALL captured events
        print(f"\n📋 Total events captured: {len(captured_events)}")
        for i, event in enumerate(captured_events):
            print(f"   {i+1}. {event['type']}: {event}")
        
        # Look for workflow_summary event specifically
        workflow_summary_events = [e for e in captured_events if e.get("type") == "workflow_summary"]
        debug_events = [e for e in captured_events if e.get("type") == "debug"]
        
        if workflow_summary_events:
            print(f"\n✅ SUCCESS: Found {len(workflow_summary_events)} workflow_summary event(s)")
            for event in workflow_summary_events:
                print(f"   📊 Summary for: {event.get('summary', {}).get('workflow_name')}")
                print(f"   📊 Token usage: {event.get('summary', {}).get('token_usage', {}).get('total_tokens', 0)} tokens")
        else:
            print(f"\n❌ FAILED: No workflow_summary events found")
            
        if debug_events:
            print(f"\n🐛 Debug events found: {len(debug_events)}")
            for event in debug_events:
                print(f"   🐛 {event.get('message', '')}")
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Restore original functions
        core.tools.logging.core.manager.get_logger = original_get_logger

if __name__ == "__main__":
    test_summary_sink_emission()
