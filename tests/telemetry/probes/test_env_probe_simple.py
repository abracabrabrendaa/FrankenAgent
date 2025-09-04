#!/usr/bin/env python3
"""
Simple test to verify env_probe functionality
Based on LOGGING_SYSTEM_SCRATCHPAD.md patterns
"""

import os
import json
from pathlib import Path

# Set environment variables BEFORE importing logging
os.environ["ENV_PROBE_DEBUG"] = "true"
os.environ["LOG_LEVEL"] = "DEBUG"
os.environ["LOG_CONSOLE"] = "false"
os.environ["LOG_FILE"] = "true"
os.environ["LOG_FILE_PATH"] = "./test_env_probe.jsonl"

# Now import logging system
from core.tools.logging.utils.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger, emit

def test_env_probe():
    """Test if env_probe sink is working"""
    print("🧪 Testing env_probe functionality...")
    
    # Reset bootstrap state to clear any existing logging state
    reset_bootstrap_state()
    
    # Initialize logging system
    init_logging()
    
    # Get logger
    logger = get_logger()
    
    print(f"✅ Logger initialized")
    print(f"🔍 Logger has {len(logger.sink_manager.sinks)} sinks")
    
    # Show what sinks are registered
    for i, s in enumerate(logger.sink_manager.sinks):
        print(f"🔍 Sink {i}: {type(s).__name__}")
        wrapped = getattr(s, 'sink', None)
        if wrapped:
            print(f"🔍   Wrapped: {type(wrapped).__name__}")
    
    # Emit a test event to create the log file
    print("📝 Emitting test event...")
    emit("workflow_start", workflow_name="env_probe_test")
    
    # Emit env_probe event
    print("🔍 Emitting env_probe event...")
    emit("env_probe", probe_point="simple_test")
    
    # Flush all sinks
    print("💾 Flushing sinks...")
    for s in logger.sink_manager.sinks:
        if hasattr(s, "flush"):
            s.flush()
        # Also try to flush the underlying sink if it's wrapped
        wrapped = getattr(s, 'sink', None)
        if wrapped and hasattr(wrapped, "flush"):
            wrapped.flush()
    
    # Check if log file was created
    log_file = Path("test_env_probe.jsonl")
    if log_file.exists():
        print(f"✅ Log file created: {log_file}")
        print(f"📊 File size: {log_file.stat().st_size} bytes")
        
        # Read and parse the log file
        try:
            lines = [json.loads(l) for l in log_file.read_text().splitlines()]
            print(f"📝 Found {len(lines)} events in file")
            
            # Show event types
            for i, ev in enumerate(lines):
                event_type = ev.get('kind', ev.get('type', 'unknown'))
                name = ev.get('workflow_name', ev.get('probe_point', 'no_name'))
                print(f"📝 Event {i}: {event_type} - {name}")
            
            # Find env_probe events
            env_probe_events = [e for e in lines if e.get("kind") == "env_probe"]
            if env_probe_events:
                print(f"✅ Found {len(env_probe_events)} env_probe events!")
                
                # Check the most recent env_probe event
                ev = env_probe_events[-1]
                print(f"🔍 Latest env_probe: {ev.get('probe_point')}")
                
                # Check enrichment
                if ev.get("logger_state"):
                    print("✅ Event enriched with logger state")
                else:
                    print("❌ Event missing logger state enrichment")
                    
                if ev.get("sinks"):
                    print("✅ Event enriched with sink status")
                else:
                    print("❌ Event missing sink status enrichment")
                    
            else:
                print("❌ No env_probe events found in log file")
                
        except Exception as e:
            print(f"❌ Error reading log file: {e}")
    else:
        print("❌ Log file was not created")
    
    print("🧪 Test completed")

if __name__ == "__main__":
    test_env_probe()
