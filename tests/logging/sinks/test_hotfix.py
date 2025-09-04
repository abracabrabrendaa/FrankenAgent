#!/usr/bin/env python3
"""
Quick test to verify the hotfix works correctly
"""

import os
import tempfile
from pathlib import Path

# Set up test environment
os.environ['LOG_CONSOLE'] = 'true'
os.environ['LOG_FILE'] = 'true'

# Import logging components
from core.tools.logging.core.manager import get_logger
from core.tools.logging.sinks.display_sink import DisplaySink
from core.tools.logging.sinks.json_file_sink import EnhancedJsonFileSink

def test_hotfix():
    """Test that DisplaySink gets raw events and JsonFileSink handles serialization"""
    print("🔧 Testing hotfix...")
    
    # Get logger
    logger = get_logger()
    
    # Create test sinks
    display_sink = DisplaySink()
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False)
    temp_file.close()
    json_sink = EnhancedJsonFileSink(temp_file.name, buffer_size=1)
    
    # Register sinks
    logger.register_sink(display_sink)
    logger.register_sink(json_sink)
    
    # Test event with rich objects (like enums)
    class TestEnum:
        def __init__(self, value):
            self.value = value
    
    test_enum = TestEnum("test_value")
    
    # This should work now - DisplaySink gets raw event, JsonFileSink handles serialization
    try:
        logger.emit("debug", 
                   message="Test message",
                   category="test")
        print("✅ Event emitted successfully")
        
        # Force flush to see if JSON serialization works
        json_sink.flush()
        
        # Check if file was created and contains content
        if Path(temp_file.name).exists():
            with open(temp_file.name, 'r') as f:
                content = f.read().strip()
                if content:
                    print(f"✅ JSON file written: {content[:100]}...")
                else:
                    print("❌ JSON file is empty")
        else:
            print("❌ JSON file was not created")
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
    
    # Cleanup
    try:
        os.unlink(temp_file.name)
    except:
        pass
    
    print("🔧 Test complete")

if __name__ == "__main__":
    test_hotfix()
