"""
Base engine adapter interface
All engine adapters must implement this interface
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, AsyncGenerator
from core.workflows.main.utils.workflow_config import WorkflowConfig


class BaseEngineAdapter(ABC):
    """Base interface for engine-specific workflow execution"""
    
    @abstractmethod
    async def execute(
        self, 
        config: WorkflowConfig, 
        inputs: Dict[str, Any], 
        goal: Optional[str] = None, 
        execution_id: Optional[str] = None, 
        checkpointer=None, 
        timeout: float = 300.0,
        streaming_manager=None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute workflow using this engine"""
        pass
