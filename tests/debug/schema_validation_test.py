#!/usr/bin/env python3
"""
Test script to verify schema validation fixes
"""

import os
import sys

# Set up environment for testing
os.environ["LOG_LEVEL"] = "DEBUG"
os.environ["LOG_CONSOLE"] = "true"

def test_schema_validation():
    """Test that schema validation works correctly after fixes"""
    
    print("🔍 TESTING SCHEMA VALIDATION FIXES")
    print("=" * 50)
    
    try:
        # Import the fixed schema validation
        from core.tools.logging.schema_utils import validate_event_schema, validate_event
        from core.tools.logging.debug import debug
        print("✅ Imported schema validation modules")
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    
    # Test 1: Debug event validation
    print("\n1️⃣  Testing Debug Event Validation:")
    print("-" * 30)
    
    debug_payload = {
        "message": "Test debug message",
        "category": "test",
        "context": {"test_key": "test_value"}
    }
    
    try:
        is_valid, errors = validate_event("debug", debug_payload)
        if is_valid:
            print("✅ Debug event validation passed")
        else:
            print(f"❌ Debug event validation failed: {errors}")
            return False
    except Exception as e:
        print(f"❌ Debug event validation error: {e}")
        return False
    
    # Test 1b: Debug event with arbitrary fields
    print("\n1️⃣b Testing Debug Event with Arbitrary Fields:")
    print("-" * 40)
    
    debug_payload_with_arbitrary = {
        "message": "Test debug message",
        "category": "test",
        "context": {"test_key": "test_value"},
        "arbitrary_field": "arbitrary_value",
        "nested_data": {"level1": {"level2": "value"}},
        "list_data": [1, 2, 3, "mixed", {"dict": "in_list"}]
    }
    
    try:
        is_valid, errors = validate_event("debug", debug_payload_with_arbitrary)
        if is_valid:
            print("✅ Debug event with arbitrary fields validation passed")
            print("   - Arbitrary fields accepted: arbitrary_field, nested_data, list_data")
        else:
            print(f"❌ Debug event with arbitrary fields validation failed: {errors}")
            return False
    except Exception as e:
        print(f"❌ Debug event with arbitrary fields validation error: {e}")
        return False
    
    # Test 2: Agent Output event validation
    print("\n2️⃣  Testing Agent Output Event Validation:")
    print("-" * 30)
    
    agent_output_payload = {
        "node_name": "test_node",
        "agent_name": "test_agent",
        "output": {"result": "test_result", "status": "success"},  # Complex object
        "config": {"timeout": 30}
    }
    
    try:
        is_valid, errors = validate_event("agent_output", agent_output_payload)
        if is_valid:
            print("✅ Agent output event validation passed")
        else:
            print(f"❌ Agent output event validation failed: {errors}")
            return False
    except Exception as e:
        print(f"❌ Agent output event validation error: {e}")
        return False
    
    # Test 3: Debug logging with complex context
    print("\n3️⃣  Testing Debug Logging with Complex Context:")
    print("-" * 30)
    
    try:
        debug.log("Test message", 
                 category="test", 
                 complex_data={"nested": {"key": "value"}},
                 list_data=[1, 2, 3],
                 number_data=42)
        print("✅ Debug logging with complex context worked")
        print("   - Arbitrary fields accepted without validation errors")
    except Exception as e:
        print(f"❌ Debug logging failed: {e}")
        return False
    
    print("\n🎉 ALL TESTS PASSED!")
    return True

if __name__ == "__main__":
    success = test_schema_validation()
    sys.exit(0 if success else 1)
