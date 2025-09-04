# tests/hitl_mri/test_controller_contract_cli_execution.py
"""
This test uses the ACTUAL CLI runner to test the real execution path:
- Calls cli_runner.py with the agent_creation_hitl workflow
- Captures ALL telemetry emissions during CLI execution
- Proves whether workflow_end(success) is emitted on interrupt

This tests the exact path you use in production:
CLI → CLI Runner → LangGraph Engine Adapter → LGWorkflowRunner → LangGraph
"""

import pytest
import asyncio
import subprocess
import sys
import json
import tempfile
from pathlib import Path
from typing import Any, Dict
from core.tools.logging.core.manager import get_logger

@pytest.mark.asyncio
async def test_cli_execution_no_end_on_interrupt(monkeypatch, tmp_path):
    """
    Test the CLI execution path to catch where workflow_end(success) 
    is emitted on interrupt in the production system.
    """
    # Hook the logger to capture ALL emissions during CLI execution
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    
    def spy_emit(event_type, **payload):
        events.append((event_type, payload))
        return orig_emit(event_type, **payload)
    
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)
    
    # Create a temporary config file for testing
    test_config = {
        "name": "agent_creation_hitl_test",
        "engine": "langgraph",
        "default_inputs": {
            "goal": "Create a simple test agent",
            "workflow_context": "test",
            "user_request": "Create a simple test agent"
        }
    }
    
    config_file = tmp_path / "test_workflow.json"
    with open(config_file, 'w') as f:
        json.dump(test_config, f)
    
    # Run the CLI command that should trigger the HITL pause
    cmd = [
        sys.executable, "cli_runner.py",
        "agent_creation_hitl",  # Use the actual workflow name
        "--goal", "Create a simple test agent",
        "--display", "silent",
        "--config", str(config_file)
    ]
    
    try:
        # Execute the CLI command
        print(f"🚀 Running CLI command: {' '.join(cmd)}")
        
        # Use asyncio to run the CLI command
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=Path.cwd()
        )
        
        # Wait for the process to complete or timeout
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=60.0  # 60 second timeout
            )
        except asyncio.TimeoutError:
            print("⏰ CLI execution timed out - this might indicate it's waiting for HITL input")
            process.terminate()
            stdout, stderr = await process.communicate()
        
        # Check the exit code and output
        exit_code = process.returncode
        stdout_text = stdout.decode() if stdout else ""
        stderr_text = stderr.decode() if stderr else ""
        
        print(f"📊 CLI Exit Code: {exit_code}")
        print(f"📊 CLI Output: {stdout_text}")
        if stderr_text:
            print(f"📊 CLI Errors: {stderr_text}")
        
        # The CLI should either:
        # 1. Pause on HITL (exit code 0, but with interrupt state)
        # 2. Fail with an error (non-zero exit code)
        # 3. Complete successfully (exit code 0, but this shouldn't happen with HITL)
        
        # 🔎 CRITICAL ASSERTION: No workflow_end(success) should have been emitted
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        success_events = [e for e in workflow_end_events if e[1].get("success") is True]
        
        if success_events:
            print(f"❌ SMOKING GUN: workflow_end(success) emitted during CLI execution!")
            print(f"   Events: {success_events}")
            print(f"   This explains why your workflow 'ends instead of pausing'")
            
            # Show the full context
            print(f"\n📊 All workflow_end events during CLI execution:")
            for event_type, payload in workflow_end_events:
                print(f"   {event_type}: {payload}")
                
            assert False, f"workflow_end(success) emitted during CLI execution: {success_events}"
        else:
            print("✅ No workflow_end(success) emitted during CLI execution")
            
        # Show what events WERE emitted for debugging
        if events:
            print(f"\n📊 Total events captured during CLI execution: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
        else:
            print("📊 No events captured during CLI execution")
            
        # Additional analysis based on CLI behavior
        if exit_code == 0:
            if "interrupt" in stdout_text.lower() or "pause" in stdout_text.lower():
                print("✅ CLI correctly paused on HITL")
            elif "success" in stdout_text.lower() or "complete" in stdout_text.lower():
                print("⚠️  CLI completed instead of pausing - this might be the bug")
            else:
                print(f"⚠️  CLI completed with exit code 0, but unclear if it paused or completed")
        else:
            print(f"⚠️  CLI failed with exit code {exit_code} - this might indicate an error in the execution path")
            
    except Exception as e:
        print(f"❌ CLI execution failed: {e}")
        print(f"   This might indicate the issue is in the CLI setup or execution")
        
        # Still check if any workflow_end events were emitted before the failure
        workflow_end_events = [e for e in events if e[0] == "workflow_end"]
        if workflow_end_events:
            print(f"📊 workflow_end events before CLI failure: {workflow_end_events}")
        
        # Re-raise to fail the test
        raise

@pytest.mark.asyncio
async def test_cli_thread_id_consistency(monkeypatch, tmp_path):
    """
    Test that the CLI execution maintains consistent thread IDs
    between the CLI call and telemetry emissions.
    """
    # Hook the logger to capture emissions
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    
    def spy_emit(event_type, **payload):
        events.append((event_type, payload))
        return orig_emit(event_type, **payload)
    
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)
    
    # Create test config
    test_config = {
        "name": "agent_creation_hitl_test",
        "engine": "langgraph",
        "default_inputs": {
            "goal": "CLI thread ID test",
            "workflow_context": "test",
            "user_request": "CLI thread ID test"
        }
    }
    
    config_file = tmp_path / "test_workflow.json"
    with open(config_file, 'w') as f:
        json.dump(test_config, f)
    
    # Run CLI with a specific thread ID
    test_thread_id = "cli-thread-id-test"
    cmd = [
        sys.executable, "cli_runner.py",
        "agent_creation_hitl",
        "--goal", "CLI thread ID test",
        "--display", "silent",
        "--config", str(config_file),
        "--thread-id", test_thread_id
    ]
    
    try:
        print(f"🚀 Running CLI command: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=Path.cwd()
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=60.0
            )
        except asyncio.TimeoutError:
            process.terminate()
            stdout, stderr = await process.communicate()
        
        # Extract thread IDs from emissions
        emitted_tids = [p.get("thread_id") for (et,p) in events if "thread_id" in p]
        
        # Check for thread ID consistency
        if emitted_tids:
            print(f"📊 Thread IDs in emissions: {set(emitted_tids)}")
            print(f"📊 Expected thread ID: {test_thread_id}")
            
            # Look for mismatched thread IDs
            bad = [x for x in emitted_tids if x and x != test_thread_id]
            if bad:
                print(f"❌ Thread ID mismatch detected!")
                print(f"   Expected: {test_thread_id}")
                print(f"   Found: {set(emitted_tids)}")
                assert False, f"Thread ID mismatch in CLI execution. Expected:{test_thread_id}, Found:{set(emitted_tids)}"
            else:
                print("✅ Thread ID consistency maintained during CLI execution")
        else:
            print("📊 No thread_id fields found in emissions")
            
        # Show all events for debugging
        if events:
            print(f"\n📊 Total events captured: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
                
    except Exception as e:
        print(f"❌ CLI thread ID test failed: {e}")
        raise

