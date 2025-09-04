#!/usr/bin/env python3
"""
Concurrency stress test for EnhancedJsonFileSink
Runs multiple parallel workflows to validate sink under real load
"""

import os
import sys
import json
import asyncio
import time
import argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess

def setup_test_environment():
    """Set up environment for concurrency testing"""
    print("🔧 Setting up concurrency test environment...")
    
    # Set environment variables for logging
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["LOG_CONSOLE"] = "false"
    os.environ["LOG_SCHEMA_VALIDATION"] = "false"  # Will test with true later
    os.environ["LOG_FILE"] = "true"
    os.environ["LOG_FILE_PATH"] = "data/logs/concurrency_test.jsonl"
    
    # Force fast flush for testing
    os.environ["LOG_FLUSH_INTERVAL"] = "0.1"
    
    # Ensure log directory exists
    Path("data/logs").mkdir(parents=True, exist_ok=True)
    
    # Clear test log file for clean test
    log_file = Path("data/logs/concurrency_test.jsonl")
    if log_file.exists():
        log_file.unlink()
        print("   ✅ Cleared test log file")
    
    print("   ✅ Concurrency test environment ready")
    print(f"   LOG_FILE_PATH: {os.environ.get('LOG_FILE_PATH')}")
    
    # Explicitly register the EnhancedJsonFileSink with proper config
    try:
        from core.tools.logging.core.manager import get_logger
        from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin
        
        logger = get_logger()
        JsonFileSinkPlugin.register(logger, {
            "path": os.environ["LOG_FILE_PATH"],
            "flush_interval": float(os.environ.get("LOG_FLUSH_INTERVAL", "1.0")),
            "buffer_size": 100,
            "rotation": {
                "max_bytes": 100_000_000,
                "backup_count": 7
            }
        })
        
        print("   ✅ EnhancedJsonFileSink explicitly registered")
        
    except Exception as e:
        print(f"   ⚠️  Warning: Could not register sink: {e}")

async def run_single_workflow(workflow_id: int):
    """Run a single workflow instance"""
    try:
        from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
        
        runner = SimpleWorkflowRunner(display_mode="silent")
        
        result = await runner.run_workflow(
            workflow_name="json_sink_smoke_test",
            inputs={"goal": f"Concurrency test workflow {workflow_id}"}
        )
        
        return True, workflow_id
        
    except Exception as e:
        import traceback
        print(f"   ❌ Workflow {workflow_id} failed: {e}")
        print(f"   📋 Traceback: {traceback.format_exc()}")
        return False, workflow_id

async def run_concurrency_test(num_workflows: int = 5):
    """Run multiple workflows in parallel"""
    if num_workflows is None:
        num_workflows = int(os.getenv("CONCURRENCY_LEVEL", "5"))
    
    print(f"\n🚀 Running {num_workflows} parallel workflows...")
    
    start_time = time.time()
    
    # Run workflows concurrently
    tasks = [run_single_workflow(i) for i in range(num_workflows)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    end_time = time.time()
    duration = end_time - start_time
    
    # Count successes and failures
    successes = sum(1 for result in results if isinstance(result, tuple) and result[0])
    failures = len(results) - successes
    
    print(f"   📊 Results: {successes} successful, {failures} failed")
    print(f"   ⏱️  Duration: {duration:.2f}s")
    print(f"   📈 Throughput: {num_workflows/duration:.2f} workflows/second")
    
    return successes == num_workflows

def force_flush_sinks():
    """Force flush all sinks to ensure buffered events are written"""
    print("\n🔄 Forcing sink flush...")
    
    try:
        from core.tools.logging.core.manager import get_logger
        
        logger = get_logger()
        
        if hasattr(logger, 'sinks'):
            for sink in logger.sinks:
                if hasattr(sink, 'close'):
                    sink.close()
                    print(f"   ✅ Closed sink: {type(sink).__name__}")
        
        print("   ✅ All sinks flushed")
        return True
        
    except Exception as e:
        print(f"   ⚠️  Warning: Could not force flush sinks: {e}")
        return False

def validate_jsonl_with_jq():
    """Validate JSONL integrity using jq"""
    print("\n🔍 Validating JSONL with jq...")
    
    log_file = Path("data/logs/concurrency_test.jsonl")
    
    if not log_file.exists():
        print("   ❌ Log file not found!")
        return False
    
    try:
        # Use jq to validate JSON (streaming approach for large files)
        result = subprocess.run(
            ["jq", "-c", "."],
            input=log_file.read_text(),
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            print(f"   ❌ jq validation failed: {result.stderr}")
            return False
        
        # Count lines
        lines = result.stdout.strip().split('\n')
        line_count = len([line for line in lines if line.strip()])
        
        print(f"   📊 Total lines: {line_count}")
        print("   ✅ jq validation passed - all lines are valid JSON")
        return True
        
    except subprocess.TimeoutExpired:
        print("   ❌ jq validation timed out")
        return False
    except FileNotFoundError:
        print("   ❌ jq not found - falling back to Python validation")
        return validate_jsonl_with_python()
    except Exception as e:
        print(f"   ❌ jq validation error: {e}")
        return False

def validate_jsonl_with_python():
    """Fallback JSONL validation using Python"""
    print("   🔄 Using Python JSON validation...")
    
    log_file = Path("data/logs/concurrency_test.jsonl")
    line_count = 0
    json_errors = 0
    
    try:
        with open(log_file, 'r') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                line_count += 1
                try:
                    json.loads(line)
                except json.JSONDecodeError as e:
                    json_errors += 1
                    print(f"   ❌ JSON error at line {line_num}: {e}")
        
        print(f"   📊 Total lines: {line_count}")
        print(f"   📊 JSON errors: {json_errors}")
        
        if json_errors == 0:
            print("   ✅ Python validation passed - all lines are valid JSON")
            return True
        else:
            print("   ❌ Python validation failed - JSON errors found")
            return False
            
    except Exception as e:
        print(f"   ❌ Error reading log file: {e}")
        return False

def check_sink_health():
    """Check sink health metrics"""
    print("\n🏥 Checking sink health...")
    
    try:
        from core.tools.logging.core.manager import get_logger
        
        logger = get_logger()
        
        if hasattr(logger, 'sinks'):
            for sink in logger.sinks:
                if hasattr(sink, 'get_health'):
                    health = sink.get_health()
                    print(f"   📊 {type(sink).__name__} health: {health}")
                    
                    # Check for errors
                    if health.get('error_count', 0) > 0:
                        print(f"   ❌ Sink has {health['error_count']} errors!")
                        return False
                    else:
                        print(f"   ✅ Sink has no errors")
                    
                    # Check write count (should be > 0 for successful test)
                    write_count = health.get('write_count', 0)
                    if write_count > 0:
                        print(f"   ✅ Sink wrote {write_count} events")
                    else:
                        print(f"   ⚠️  Warning: Sink wrote 0 events")
        
        return True
        
    except Exception as e:
        print(f"   ⚠️  Warning: Could not check sink health: {e}")
        return False

async def main():
    """Main concurrency test function"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="JSON Sink Concurrency Stress Test")
    parser.add_argument("--concurrency", "-c", type=int, default=None,
                       help="Number of parallel workflows (default: 5 or CONCURRENCY_LEVEL env var)")
    parser.add_argument("--schema-validation", action="store_true",
                       help="Enable schema validation (default: disabled for speed)")
    args = parser.parse_args()
    
    print("🧪 JSON Sink Concurrency Stress Test")
    print("=" * 50)
    
    # Override schema validation if requested
    if args.schema_validation:
        os.environ["LOG_SCHEMA_VALIDATION"] = "true"
        print("🔍 Schema validation enabled")
    
    # Setup
    setup_test_environment()
    
    # Run concurrency test with configurable parallelism
    concurrency_level = args.concurrency or int(os.getenv("CONCURRENCY_LEVEL", "5"))
    print(f"📊 Using concurrency level: {concurrency_level}")
    success = await run_concurrency_test(num_workflows=concurrency_level)
    if not success:
        print("\n❌ Test failed during workflow execution")
        return False
    
    # Force flush all sinks
    force_flush_sinks()
    
    # Brief wait for any final async operations
    time.sleep(0.5)
    
    # Validate results
    jq_ok = validate_jsonl_with_jq()
    health_ok = check_sink_health()
    
    # Final result
    if jq_ok and health_ok:
        print("\n✅ CONCURRENCY TEST PASSED")
        print("   - All parallel workflows executed successfully")
        print("   - JSONL validates with jq")
        print("   - Sink health metrics show no errors")
        return True
    else:
        print("\n❌ CONCURRENCY TEST FAILED")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1) 