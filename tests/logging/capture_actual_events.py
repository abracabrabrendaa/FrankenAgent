"""
Capture Actual Events from Event Bus

This script captures all events being emitted during workflow execution
to understand what events need telemetry coverage.
"""

import os
import sys
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.tools.logging.core.manager import get_logger

def capture_all_events():
    """Capture all events emitted during workflow execution"""
    captured_events = defaultdict(list)
    event_counts = defaultdict(int)
    
    def capture_event(event):
        event_type = event.get("type", event.get("event_type", "unknown"))
        captured_events[event_type].append(event)
        event_counts[event_type] += 1
        print(f"📡 Captured: {event_type}")
    
    # Get logger instance and add listeners for all known event types
    logger = get_logger()
    
    # Get all known event types from the models
    from core.tools.logging.schemas.models import EVENT_MODELS
    all_event_types = list(EVENT_MODELS.keys())
    
    print(f"🎯 Monitoring {len(all_event_types)} event types:")
    for event_type in all_event_types:
        logger.add_event_listener(event_type, capture_event)
        print(f"  - {event_type}")
    
    print("\n🚀 Running test workflow...")
    
    # Run test workflow
    run_comprehensive_test_workflow()
    
    print(f"\n📊 Event Capture Summary:")
    print(f"Total events captured: {sum(event_counts.values())}")
    print(f"Unique event types: {len(captured_events)}")
    
    print(f"\n📈 Event Counts:")
    for event_type, count in sorted(event_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {event_type}: {count}")
    
    print(f"\n🔍 Detailed Event Analysis:")
    for event_type, events in captured_events.items():
        print(f"\n{event_type} ({len(events)} events):")
        if events:
            # Show sample event structure
            sample_event = events[0]
            print(f"  Sample fields: {list(sample_event.keys())}")
            print(f"  Sample data: {json.dumps(sample_event, default=str, indent=4)[:200]}...")
    
    return captured_events, event_counts

def run_comprehensive_test_workflow():
    """Run a comprehensive test workflow that generates various events"""
    logger = get_logger()
    
    # Workflow lifecycle events
    logger.emit("workflow_start", workflow_name="comprehensive_test", goal="Test all event types", node_count=3)
    
    # Node execution events
    logger.emit("node_start", node_name="test_node_1", agent_name="test_agent_1")
    logger.emit("node_progress", node_name="test_node_1", message="Processing step 1")
    logger.emit("agent_run", agent_name="test_agent_1", task="Test task", duration_ms=150, tokens_prompt=100, tokens_completion=50, success=True)
    logger.emit("agent_output", node_name="test_node_1", agent_name="test_agent_1", output="Test output")
    logger.emit("node_end", node_name="test_node_1", success=True, duration_ms=200)
    
    # Agent lifecycle events
    logger.emit("agent_start", agent_name="test_agent_2")
    logger.emit("agent_result", agent_name="test_agent_2", result_preview="Test result")
    logger.emit("agent_completion", agent_name="test_agent_2", turn_number=1)
    
    # Collaboration events
    logger.emit("collaboration_start", session_id="test_session", pattern_type="test_pattern")
    logger.emit("agent_selected", agent_name="test_agent_3", turn_number=1)
    logger.emit("collaboration_completion", session_id="test_session", final_turn=1)
    
    # HITL events
    logger.emit("hitl_request", request_id="test_request", stage="test_stage", confidence_score=0.8, content_summary="Test content")
    logger.emit("hitl_prompt", agent_name="test_agent_4", content_preview="Test prompt")
    logger.emit("hitl_response", request_id="test_request", decision="approve")
    logger.emit("hitl_decision", agent_name="test_agent_4", feedback_preview="Test feedback", decision="approve")
    logger.emit("hitl_metrics", agent_name="test_agent_4", metrics_data={"test": "data"})
    
    # QA and refinement events
    logger.emit("qa_analysis", qa_verdict="pass", confidence=0.9, issues=[], suggestions=[])
    logger.emit("refinement_cycle", iteration=1, max_iterations=3, stage="test", qa_verdict="pass", qa_reason="test", refinement_target="test")
    logger.emit("agent_refinement", agent_name="test_agent_5", iteration=1, refinement_type="test", qa_feedback="test feedback")
    
    # LLM and allocation events
    logger.emit("llm_response", agent_name="test_agent_6", model="test_model", status="success", tokens_prompt=50, tokens_completion=25)
    logger.emit("allocation", model="test_model", tokens_prompt_est=100, max_context=1000)
    
    # Workflow completion events
    logger.emit("workflow_completion", goal="Test goal", final_iteration=1, max_iterations=3, final_qa_verdict="pass")
    logger.emit("workflow_summary", workflow_name="comprehensive_test", total_events=20, duration_ms=500, success=True)
    logger.emit("workflow_end", workflow_name="comprehensive_test", success=True, duration_ms=500)
    
    # Error and debug events
    logger.emit("error", error_type="test_error", error_message="Test error message")
    logger.emit("debug", message="Test debug message", category="test")
    
    # Lazy loading events
    logger.emit("lazy_load", component_name="test_component", component_type="test_type", load_time=100, agent_name="test_agent_7")
    logger.emit("lazy_cleanup", cleaned_components=["test_component"], agent_name="test_agent_7")

if __name__ == "__main__":
    print("🔍 Starting Event Capture Analysis...")
    
    # Ensure output directory exists
    output_dir = Path("tests/output")
    output_dir.mkdir(exist_ok=True)
    
    captured_events, event_counts = capture_all_events()
    
    print(f"\n✅ Analysis Complete!")
    print(f"Found {len(captured_events)} event types that need telemetry coverage")
    
    # Save results to file for reference
    results = {
        "timestamp": datetime.now().isoformat(),
        "total_events": sum(event_counts.values()),
        "unique_event_types": len(captured_events),
        "event_counts": dict(event_counts),
        "sample_events": {event_type: events[0] if events else None for event_type, events in captured_events.items()}
    }
    
    output_file = output_dir / "event_capture_results.json"
    with open(output_file, "w") as f:
        json.dump(results, f, default=str, indent=2)
    
    print(f"📄 Results saved to {output_file}") 