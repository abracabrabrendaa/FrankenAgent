#!/usr/bin/env python3
"""
Workflow Executor - Pure orchestration layer
Delegates all engine-specific logic to specialized adapters
"""

from typing import Dict, Any, Optional, AsyncGenerator
from core.workflows.main.engine_adapters import AutoGenEngineAdapter, LangGraphEngineAdapter, CrewAIEngineAdapter
from core.workflows.main.utils.resource_orchestrator import ResourceOrchestrator
from core.tools.logging.core.manager import get_logger, init_logging
import os

init_logging()
def _logger():
    return get_logger()
class WorkflowExecutor:
    """Pure orchestration - delegates everything to specialized components"""
    
    def __init__(self, config_loader, streaming_manager=None):
        self.config_loader = config_loader
        self.streaming_manager = streaming_manager
        self.resource_orchestrator = ResourceOrchestrator()
        self.engine_adapters = {
            "autogen": AutoGenEngineAdapter(),
            "langgraph": LangGraphEngineAdapter(),
            "crewai": CrewAIEngineAdapter()
        }
        

    
    async def execute_workflow(self, workflow_name: str, inputs: Dict[str, Any], goal: Optional[str] = None, checkpointer=None, timeout: float = 300.0) -> AsyncGenerator[Dict[str, Any], None]:
        """Pure orchestration - no engine-specific logic"""
        
        # Load workflow configuration
        config = self.config_loader.load_workflow(workflow_name)
        
        # Register resources once via ResourceOrchestrator
        execution_id = self.resource_orchestrator.prepare_execution(inputs, config)
        
        # Delegate to appropriate engine adapter
        if config.engine not in self.engine_adapters:
            raise ValueError(f"Unsupported engine: {config.engine}")
        
        adapter = self.engine_adapters[config.engine]
        
        async for result in adapter.execute(
            config=config,
            inputs=inputs,
            goal=goal,
            execution_id=execution_id,
            checkpointer=checkpointer,
            timeout=timeout,
            streaming_manager=self.streaming_manager
        ):
            yield result 