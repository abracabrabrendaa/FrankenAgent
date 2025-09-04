#!/usr/bin/env python3
"""
Comprehensive debug script to trace sink registration and dispatch
"""

import sys
import os
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.tools.logging.core.manager import get_logger

def test_comprehensive():
    """Test the entire sink registration and dispatch process"""
    print("=== Comprehensive Sink Debug ===")
    
    # Get the logger
    logger = get_logger()
    
    # Check initial state
    print(f"Initial sinks count: {len(logger.sink_manager.sinks)}")
    print(f"Initial _registered_sinks count: {len(logger.sink_manager._registered_sinks)}")
    
    for i, sink in enumerate(logger.sink_manager.sinks):
        sink_type = sink.__class__.__name__
        if hasattr(sink, 'sink'):
            actual_sink = sink.sink
            actual_type = actual_sink.__class__.__name__
            print(f"  {i}: {sink_type} -> {actual_type}")
        else:
            print(f"  {i}: {sink_type}")
    
    print("\nInitial _registered_sinks:")
    for i, (sink, config) in enumerate(logger.sink_manager._registered_sinks):
        sink_type = sink.__class__.__name__
        if hasattr(sink, 'sink'):
            actual_sink = sink.sink
            actual_type = actual_sink.__class__.__name__
            print(f"  {i}: {sink_type} -> {actual_type} with config {config}")
        else:
            print(f"  {i}: {sink_type} with config {config}")
    
    # Now try to replace the jsonfile sink
    print("\n=== Replacing JsonFileSink ===")
    from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin
    
    # Remove existing jsonfile sinks from BOTH lists
    original_sinks_count = len(logger.sink_manager.sinks)
    original_registered_count = len(logger.sink_manager._registered_sinks)
    
    logger.sink_manager.sinks = [s for s in logger.sink_manager.sinks 
                                if not hasattr(s, 'sink') or 
                                not s.sink.__class__.__name__ == 'EnhancedJsonFileSink']
    
    logger.sink_manager._registered_sinks = [(s, config) for s, config in logger.sink_manager._registered_sinks
                                            if not hasattr(s, 'sink') or 
                                            not s.sink.__class__.__name__ == 'EnhancedJsonFileSink']
    
    print(f"After removal - sinks: {len(logger.sink_manager.sinks)} (removed {original_sinks_count - len(logger.sink_manager.sinks)})")
    print(f"After removal - _registered_sinks: {len(logger.sink_manager._registered_sinks)} (removed {original_registered_count - len(logger.sink_manager._registered_sinks)})")
    
    # Register new jsonfile sink with test path
    test_path = "/tmp/test_comprehensive.jsonl"
    print(f"\nRegistering new sink with path: {test_path}")
    JsonFileSinkPlugin.register(logger, {"path": test_path})
    
    print(f"\nAfter registration - sinks count: {len(logger.sink_manager.sinks)}")
    print(f"After registration - _registered_sinks count: {len(logger.sink_manager._registered_sinks)}")
    
    # Check final state
    print("\nFinal sinks:")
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
    
    print("\nFinal _registered_sinks:")
    for i, (sink, config) in enumerate(logger.sink_manager._registered_sinks):
        sink_type = sink.__class__.__name__
        if hasattr(sink, 'sink'):
            actual_sink = sink.sink
            actual_type = actual_sink.__class__.__name__
            print(f"  {i}: {sink_type} -> {actual_type} with config {config}")
            if actual_type == 'EnhancedJsonFileSink':
                print(f"    File path: {getattr(actual_sink, 'file_path', 'N/A')}")
        else:
            print(f"  {i}: {sink_type} with config {config}")
    
    # Try to emit an event
    print("\n=== Testing Event Emission ===")
    logger.emit("workflow_start", workflow_name="test_comprehensive")
    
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
    test_comprehensive()
