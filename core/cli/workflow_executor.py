"""
Simple workflow execution using the unified WorkflowExecutor
"""

import sys
from typing import Dict, Any
from .shutdown_handler import run_with_graceful_shutdown


async def run_workflow_unified(workflow_name: str, config: Dict[str, Any], args):
    """
    Run any workflow using the unified WorkflowExecutor infrastructure.
    
    Args:
        workflow_name: Name of the workflow to run
        config: Workflow configuration dictionary
        args: Parsed command line arguments
    """
    from .input_processor import process_workflow_inputs
    from core.workflows.main.workflow_executor import WorkflowExecutor
    from core.workflows.main.utils.workflow_config import WorkflowConfigLoader
    
    # Process inputs once
    inputs = process_workflow_inputs(config, args)
    
    # Initialize executor
    loader = WorkflowConfigLoader()
    executor = WorkflowExecutor(loader)
    
    try:
        # Single execution path for all engines
        final_state = {}
        
        async def _run():
            async for result in executor.execute_workflow(workflow_name, inputs):
                if result:
                    final_state.update(result)
        
        result = await run_with_graceful_shutdown(_run())
        return final_state
        
    except Exception as e:
        print(f"❌ Workflow '{workflow_name}' failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


async def run_autogen_cli(args):
    """
    Run AutoGen (chat) mode directly via WorkflowExecutor.
    
    Args:
        args: Parsed command line arguments
    """
    from .input_processor import process_autogen_inputs
    from core.workflows.main.workflow_executor import WorkflowExecutor
    from core.workflows.main.utils.workflow_config import WorkflowConfigLoader
    from pathlib import Path
    
    # Process inputs
    inputs = process_autogen_inputs(args)
    
    # Resolve workflow name from config path if provided
    if args.config and Path(args.config).exists():
        workflow_name = Path(args.config).stem
    else:
        workflow_name = "round_robin_trio"
    
    # Initialize executor directly
    loader = WorkflowConfigLoader()
    executor = WorkflowExecutor(loader)
    
    try:
        final_state = {}
        
        async def _run():
            async for result in executor.execute_workflow(workflow_name, inputs):
                if result:
                    final_state.update(result)
        
        await run_with_graceful_shutdown(_run())
        
    except Exception as e:
        print(f"❌ AutoGen task failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
