#!/usr/bin/env python3
"""
Debug script to test sink replacement logic
"""

import sys
import os
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.tools.logging.core.manager import get_logger

def test_sink_replacement():
    """Test if we can replace the jsonfile sink"""
    print("=== Testing Sink Replacement ===")
    
    # Get the logger
    logger = get_logger()
    
    # Check current sinks
    print(f"Current sinks count: {len(logger.sink_manager.sinks)}")
    for i, sink in enumerate(logger.sink_manager.sinks):
        sink_type = sink.__class__.__name__
        if hasattr(sink, 'sink'):
            actual_sink = sink.sink
            actual_type = actual_sink.__class__.__name__
            print(f"  {i}: {sink_type} -> {actual_type}")
        else:
            print(f"  {i}: {sink_type}")
    
    # Check current config
    print(f"\nCurrent jsonfile sink config: {logger.config.sinks['jsonfile']}")
    
    # Try to replace the sink
    from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin
    
    # Remove existing jsonfile sinks
    original_count = len(logger.sink_manager.sinks)
    logger.sink_manager.sinks = [s for s in logger.sink_manager.sinks 
                                if not hasattr(s, 'sink') or 
                                not s.sink.__class__.__name__ == 'EnhancedJsonFileSink']
    
    print(f"\nAfter removal - sinks count: {len(logger.sink_manager.sinks)}")
    print(f"Removed {original_count - len(logger.sink_manager.sinks)} sinks")
    
    # Register new jsonfile sink with test path
    test_path = "/tmp/test_sink_replacement.jsonl"
    JsonFileSinkPlugin.register(logger, {"path": test_path})
    
    print(f"\nAfter registration - sinks count: {len(logger.sink_manager.sinks)}")
    
    # Check new sinks
    for i, sink in enumerate(logger.sink_manager.sinks):
        sink_type = sink.__class__.__name__
        if hasattr(sink, 'sink'):
            actual_sink = sink.sink
            actual_type = actual_sink.__class__.__name__
            print(f"  {i}: {sink_type} -> {actual_type}")
            if actual_type == 'EnhancedJsonFileSink':
                print(f"    File path: {getattr(actual_sink, 'file_path', 'N/A')}")
        else:
            print(f"  {i}: {sink_type}")
    
    # Try to emit an event
    print("\n=== Testing Event Emission ===")
    logger.emit("workflow_start", workflow_name="test_sink_replacement")
    
    # Check if the file was created
    if os.path.exists(test_path):
        print(f"✅ Test file created: {test_path}")
        with open(test_path, 'r') as f:
            content = f.read()
            print(f"File content: {content}")
    else:
        print(f"❌ Test file not created: {test_path}")
        
        # Check what files exist in /tmp
        try:
            tmp_files = [f for f in os.listdir("/tmp") if f.endswith(".jsonl")]
            print(f"Files in /tmp: {tmp_files}")
        except:
            print("Could not list /tmp directory")
        
        # Check if it went to the default location
        default_path = "data/logs/all_events.jsonl"
        if os.path.exists(default_path):
            print(f"Event went to default location: {default_path}")
            # Check last few lines
            with open(default_path, 'r') as f:
                lines = f.readlines()
                if lines:
                    print(f"Last line: {lines[-1].strip()}")

if __name__ == "__main__":
    test_sink_replacement()
