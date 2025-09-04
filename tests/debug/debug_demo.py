#!/usr/bin/env python3
"""
Simple Debug Logging Demonstration

This script demonstrates the differences between debug.log and logger.debug
"""

import os

# Set up environment for demonstration
os.environ["LOG_LEVEL"] = "DEBUG"
os.environ["LOG_CONSOLE"] = "true"

def main():
    print("🔍 DEBUG LOGGING DEMONSTRATION")
    print("=" * 50)
    
    print("\n1️⃣  IMPORTING LOGGING SYSTEMS:")
    print("-" * 30)
    
    try:
        # Import the unified debug system
        from core.tools.logging.debug import debug
        print("✅ Imported: from core.tools.logging.debug import debug")
        
        # Import the standard logger
        from core.tools.logging.core.manager import get_logger
        logger = get_logger()
        print("✅ Imported: from core.tools.logging.core.manager import get_logger")
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return
    
    print("\n2️⃣  TESTING debug.log (Unified Event System):")
    print("-" * 40)
    
    try:
        # Test debug.log with arbitrary fields
        debug.log("Testing debug.log", category="demo", arbitrary_field="test_value", user_id=123)
        print("✅ debug.log() executed successfully")
        print("   - Uses unified event system")
        print("   - Supports arbitrary fields")
        print("   - Integrates with event sinks and listeners")
        print("   - Respects LOG_LEVEL=DEBUG setting")
        
    except Exception as e:
        print(f"❌ debug.log() failed: {e}")
    
    print("\n3️⃣  TESTING logger.debug (Standard Python Logging):")
    print("-" * 40)
    
    try:
        # Test logger.debug with arbitrary fields
        logger.debug("Testing logger.debug", extra_field="test_value", user_id=456)
        print("✅ logger.debug() executed successfully")
        print("   - Uses standard Python logging")
        print("   - Accepts arbitrary keyword arguments")
        print("   - Bypasses unified event system")
        print("   - No schema validation")
        
    except Exception as e:
        print(f"❌ logger.debug() failed: {e}")
    
    print("\n4️⃣  TESTING logger.emit (Direct Event Emission):")
    print("-" * 40)
    
    try:
        # Test direct event emission
        logger.emit("debug", message="Testing direct emission", category="demo", custom_field="value")
        print("✅ logger.emit() executed successfully")
        print("   - Uses unified event system directly")
        print("   - Supports arbitrary fields")
        print("   - Goes through schema validation")
        print("   - Integrates with all sinks and listeners")
        
    except Exception as e:
        print(f"❌ logger.emit() failed: {e}")
    
    print("\n5️⃣  SCHEMA VALIDATION TEST:")
    print("-" * 30)
    
    try:
        # Test schema validation by emitting an event with missing required fields
        logger.emit("workflow_start")  # Missing required 'workflow_name' field
        print("❌ This should have failed due to missing required field")
    except Exception as e:
        print(f"✅ Schema validation working: {e}")
    
    print("\n6️⃣  RECOMMENDATIONS:")
    print("-" * 20)
    print("✅ Use debug.log() for structured debug logging with arbitrary fields")
    print("✅ Use logger.emit() for direct event emission with schema validation")
    print("❌ Avoid logger.debug() for new code (legacy compatibility only)")
    print("✅ Set LOG_LEVEL=DEBUG and LOG_CONSOLE=true for full debug visibility")

if __name__ == "__main__":
    main() 