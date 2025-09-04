#!/usr/bin/env python3
"""
Debug script to test logging system configuration override
"""

import sys
import os
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.tools.logging.core.manager import get_logger

def test_config_override():
    """Test if we can override the logging config"""
    print("=== Testing Logging Config Override ===")
    
    # Get the logger
    logger = get_logger()
    
    # Check current config
    print(f"Current jsonfile sink config: {logger.config.sinks['jsonfile']}")
    print(f"Current jsonfile sink path: {logger.config.sinks['jsonfile'].config['path']}")
    
    # Try to override the path
    test_path = "/tmp/test_override.jsonl"
    logger.config.sinks["jsonfile"].config["path"] = test_path
    
    print(f"After override - jsonfile sink path: {logger.config.sinks['jsonfile'].config['path']}")
    
    # Check if the sink manager has the updated config
    print(f"Sink manager sinks count: {len(logger.sink_manager.sinks)}")
    
    # Try to emit an event
    print("\n=== Testing Event Emission ===")
    logger.emit("workflow_start", workflow_name="test_override")
    
    # Check if the file was created
    if os.path.exists(test_path):
        print(f"✅ Test file created: {test_path}")
        with open(test_path, 'r') as f:
            content = f.read()
            print(f"File content: {content}")
    else:
        print(f"❌ Test file not created: {test_path}")
        
        # Check what files exist in /tmp
        tmp_files = [f for f in os.listdir("/tmp") if f.endswith(".jsonl")]
        print(f"Files in /tmp: {tmp_files}")
        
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
    test_config_override()
