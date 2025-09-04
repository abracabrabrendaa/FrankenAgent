#!/usr/bin/env python3
"""
Simple debug script to test json_sink_smoke_test workflow and track events
"""

import asyncio
import json
from pathlib import Path
from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
from core.tools.logging.core.manager import get_logger
from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin

async def test_workflow():
    """Test the json_sink_smoke_test workflow and track events"""
    
    # Set up logging - removed init_logging() to prevent event accumulation
    
    # Create temp file for events
    log_path = Path.cwd() / "debug_events.jsonl"
    
    # Create runner
    runner = SimpleWorkflowRunner(display_mode="silent")
    
    # Register sink BEFORE running workflow
    logger = get_logger()
    print(f"Logger ID: {id(logger)}")
    
    JsonFileSinkPlugin.register(logger, {
        "path": str(log_path),
        "flush_interval": 0.1,
        "buffer_size": 100,
        "rotation": {
            "max_bytes": 100_000_000,
            "backup_count": 7
        }
    })
    
    print("About to run workflow...")
    
    # Run workflow
    result = await runner.run_workflow("json_sink_smoke_test", {"goal": "Create a simple agent that counts words in text"})
    
    print("Workflow completed!")
    print(f"Result keys: {list(result.keys()) if result else 'None'}")
    
    # Flush sinks safely - use getattr to avoid linter errors
    for sink in logger.sink_manager.sinks:
        try:
            flush_method = getattr(sink, 'flush', None)
            if flush_method:
                flush_method()
            close_method = getattr(sink, 'close', None)
            if close_method:
                close_method()
        except Exception as e:
            print(f"Warning: Could not close sink {type(sink).__name__}: {e}")
    
    # Read events
    if log_path.exists():
        events = [json.loads(l) for l in log_path.read_text().splitlines() if l.strip().startswith("{")]
        kinds = [e["kind"] for e in events]
        
        print(f"Total events: {len(events)}")
        print(f"Event kinds: {kinds}")
        print(f"workflow_start count: {kinds.count('workflow_start')}")
        print(f"workflow_end count: {kinds.count('workflow_end')}")
        print(f"workflow_summary count: {kinds.count('workflow_summary')}")
        
        # Show workflow_start events
        workflow_starts = [e for e in events if e["kind"] == "workflow_start"]
        for i, event in enumerate(workflow_starts):
            print(f"workflow_start {i+1}: {event}")
    else:
        print("No log file created!")

if __name__ == "__main__":
    asyncio.run(test_workflow()) 