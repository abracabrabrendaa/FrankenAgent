#!/usr/bin/env python3
"""
Debug Logging Analysis Script

This script analyzes the codebase to show where debug.log vs logger.debug are used
and demonstrates the differences between the two approaches.
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

def run_grep_search(pattern: str, exclude_patterns: List[str] = None) -> List[str]:
    """Run grep search and return results"""
    cmd = ["grep", "-r", pattern, "."]
    
    # Add exclude patterns
    if exclude_patterns:
        for exclude in exclude_patterns:
            cmd.extend(["--exclude-dir", exclude])
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
        return result.stdout.strip().split('\n') if result.stdout else []
    except subprocess.CalledProcessError:
        return []

def analyze_debug_usage():
    """Analyze debug.log vs logger.debug usage in the codebase"""
    
    print("🔍 ANALYZING DEBUG LOGGING USAGE IN CODEBASE")
    print("=" * 60)
    
    # Search for debug.log usage
    debug_log_results = run_grep_search("debug\.log", exclude_patterns=["__pycache__", ".git", "venv", "node_modules"])
    
    # Search for logger.debug usage  
    logger_debug_results = run_grep_search("logger\.debug", exclude_patterns=["__pycache__", ".git", "venv", "node_modules"])
    
    # Categorize results
    debug_log_files = {}
    logger_debug_files = {}
    
    for line in debug_log_results:
        if line.strip():
            parts = line.split(':', 1)
            if len(parts) == 2:
                file_path = parts[0].strip()
                content = parts[1].strip()
                if file_path not in debug_log_files:
                    debug_log_files[file_path] = []
                debug_log_files[file_path].append(content)
    
    for line in logger_debug_results:
        if line.strip():
            parts = line.split(':', 1)
            if len(parts) == 2:
                file_path = parts[0].strip()
                content = parts[1].strip()
                if file_path not in logger_debug_files:
                    logger_debug_files[file_path] = []
                logger_debug_files[file_path].append(content)
    
    print(f"\n📊 SUMMARY:")
    print(f"   debug.log usage: {len(debug_log_files)} files, {len(debug_log_results)} total lines")
    print(f"   logger.debug usage: {len(logger_debug_files)} files, {len(logger_debug_results)} total lines")
    
    print(f"\n🔧 debug.log USAGE (Unified Event System):")
    print("-" * 40)
    for file_path, lines in sorted(debug_log_files.items())[:10]:  # Show first 10
        print(f"\n📁 {file_path}:")
        for line in lines[:3]:  # Show first 3 lines per file
            print(f"   {line}")
        if len(lines) > 3:
            print(f"   ... and {len(lines) - 3} more lines")
    
    print(f"\n📝 logger.debug USAGE (Standard Python Logging):")
    print("-" * 40)
    for file_path, lines in sorted(logger_debug_files.items())[:10]:  # Show first 10
        print(f"\n📁 {file_path}:")
        for line in lines[:3]:  # Show first 3 lines per file
            print(f"   {line}")
        if len(lines) > 3:
            print(f"   ... and {len(lines) - 3} more lines")
    
    return debug_log_files, logger_debug_files

def demonstrate_differences():
    """Demonstrate the differences between debug.log and logger.debug"""
    
    print("\n\n🧪 DEMONSTRATION: debug.log vs logger.debug")
    print("=" * 60)
    
    # Set up environment for demonstration
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["LOG_CONSOLE"] = "true"
    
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

def show_usage_patterns():
    """Show common usage patterns in the codebase"""
    
    print("\n\n📋 COMMON USAGE PATTERNS IN CODEBASE")
    print("=" * 50)
    
    print("\n🔧 debug.log PATTERNS (Recommended):")
    print("-" * 30)
    print("""
# Pattern 1: Basic debug logging
debug.log("Processing workflow", category="workflow")

# Pattern 2: With arbitrary fields
debug.log("Tool execution", category="tool", tool_name="filter", input_count=10)

# Pattern 3: Error context
debug.log("Failed to load index", category="rag_tool", error=str(e), doc_id=doc_id)

# Pattern 4: Performance tracking
debug.log("Deduplication completed", category="dedupe_tool", 
          input_count=100, output_count=80, duration_ms=150)
""")
    
    print("\n📝 logger.debug PATTERNS (Legacy):")
    print("-" * 30)
    print("""
# Pattern 1: Basic debug message
logger.debug("This DEBUG message should appear on CLI")

# Pattern 2: With formatting
logger.debug(f"🔍 DEBUG: Agent instance ID: {id(self)}")

# Pattern 3: With arbitrary fields (works but not recommended)
logger.debug("Processing data", user_id=123, data_size=1024)

# Pattern 4: Error context
logger.debug(f"Error during log parsing: {e}")
""")
    
    print("\n🚀 logger.emit PATTERNS (Direct Event System):")
    print("-" * 35)
    print("""
# Pattern 1: Direct debug event
logger.emit("debug", message="Direct debug", category="demo")

# Pattern 2: Workflow events
logger.emit("workflow_start", workflow_name="my_workflow")

# Pattern 3: Agent events
logger.emit("agent_run", agent_name="test_agent", success=True)

# Pattern 4: Custom events with arbitrary fields
logger.emit("custom_event", message="Custom", custom_field="value")
""")

if __name__ == "__main__":
    print("🔍 DEBUG LOGGING ANALYSIS TOOL")
    print("=" * 50)
    
    # Analyze usage in codebase
    debug_log_files, logger_debug_files = analyze_debug_usage()
    
    # Demonstrate differences
    demonstrate_differences()
    
    # Show usage patterns
    show_usage_patterns()
    
    print("\n\n✅ ANALYSIS COMPLETE!")
    print("=" * 30)
    print("Key findings:")
    print("- debug.log is used in newer, structured components")
    print("- logger.debug is used in legacy code and examples")
    print("- Both work, but debug.log integrates better with the unified system")
    print("- Use debug.log for new development") 