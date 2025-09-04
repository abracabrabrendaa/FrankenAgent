"""
Simple input processing for CLI applications
"""

import json
import sys
from datetime import datetime, UTC
from typing import Dict, Any


def process_workflow_inputs(config: Dict[str, Any], args) -> Dict[str, Any]:
    """
    Process and merge workflow inputs from config and command line.
    
    Args:
        config: Workflow configuration dictionary
        args: Parsed command line arguments
        
    Returns:
        Processed inputs dictionary
    """
    # Base inputs come from config file
    inputs = config.get("default_inputs", {})
    
    # Merge in command-line overrides
    if args.inputs:
        try:
            overrides = json.loads(args.inputs)
            inputs.update(overrides)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON in --inputs: {e}")
            sys.exit(1)
    
    # Add goal if provided (for agent creation workflows)
    if args.goal:
        inputs["goal"] = args.goal
        inputs["user_request"] = args.goal
    
    # Add timestamp if not present
    if "timestamp" not in inputs:
        inputs["timestamp"] = datetime.now(UTC).isoformat()
    
    # Add HITL CLI flag if enabled
    if hasattr(args, 'hitl_cli') and args.hitl_cli:
        inputs["_enable_hitl_cli"] = True
        print("[CLI] HITL driver path active")
    
    return inputs


def process_autogen_inputs(args) -> Dict[str, Any]:
    """
    Process inputs for AutoGen CLI mode.
    
    Args:
        args: Parsed command line arguments
        
    Returns:
        Processed inputs dictionary
    """
    # Prepare inputs
    inputs = {
        "task": args.task,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    
    if args.inputs:
        try:
            input_data = json.loads(args.inputs)
            if isinstance(input_data, dict):
                inputs.update(input_data)
            else:
                inputs["input"] = str(args.inputs)
        except json.JSONDecodeError:
            # Accept raw string input for simplicity
            inputs["input"] = str(args.inputs)
    
    return inputs
