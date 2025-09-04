"""
Resource orchestrator for workflow execution
Handles execution ID generation and resource registration
"""

import time
from typing import Dict, Any
from core.workflows.main.utils.workflow_config import WorkflowConfig


class ResourceOrchestrator:
    """Handles resource preparation for workflow execution"""
    
    def prepare_execution(self, inputs: Dict[str, Any], config: WorkflowConfig) -> str:
        """Prepare execution by generating execution ID and registering resources"""
        
        # Generate execution ID if not provided
        execution_id = inputs.get("execution_id") or f"{config.name}-{int(time.time() * 1000)}"
        
        # Register resources via ResourceManager
        from core.tools.runtime.thread_registry import get_resources
        resource_manager = get_resources(execution_id)
        resource_manager.attach(execution_id, config)
        
        return execution_id
