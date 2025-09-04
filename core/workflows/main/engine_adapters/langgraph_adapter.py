"""
LangGraph engine adapter
Handles all LangGraph-specific workflow execution logic
"""

from typing import Dict, Any, Optional, AsyncGenerator, Union
from core.workflows.main.utils.workflow_config import WorkflowConfig
from core.workflows.main.engine_adapters.base import BaseEngineAdapter
# Removed build_graph import - now using LGRunnerV2 for execution
from core.tools.logging.core.decorators import log_span
from opentelemetry import baggage
from opentelemetry.context import attach, detach


# Checkpoint control flags for HITL state management
GEN_KEY = "__gen__"
HALT_KEY = "__halted__"
PAUSE_KEY = "__paused__"


class LangGraphEngineAdapter(BaseEngineAdapter):
    """Handles LangGraph workflow execution with lazy agent loading and checkpointing"""
    
    def __init__(self):
        super().__init__()
        self._app_cache = {}  # Cache for graph instances
    
    async def _get_meta(self, thread_id: str, graph=None):
        """Get checkpoint metadata for a thread - simplified for LGRunnerV2"""
        # With LGRunnerV2, metadata is handled by the runner itself
        # Return default values for compatibility
        return {GEN_KEY: 0, HALT_KEY: False, PAUSE_KEY: False}
    
    async def _set_meta(self, thread_id: str, graph=None, **kw):
        """Set checkpoint metadata for a thread - simplified for LGRunnerV2"""
        # With LGRunnerV2, metadata is handled by the runner itself
        # No-op for compatibility
        pass
    
    async def bump_generation(self, thread_id: str, graph=None) -> int:
        """Bump generation counter for epoch fencing"""
        cur = await self._get_meta(thread_id, graph)
        g = int(cur[GEN_KEY]) + 1
        await self._set_meta(thread_id, graph, **{GEN_KEY: g})
        return g
    
    async def halt(self, thread_id: str, graph=None):
        """Set halted flag to prevent further execution"""
        await self._set_meta(thread_id, graph, **{HALT_KEY: True})
    
    async def pause(self, thread_id: str, graph=None):
        """Set paused flag during HITL"""
        await self._set_meta(thread_id, graph, **{PAUSE_KEY: True})
    
    async def resume(self, thread_id: str, graph=None):
        """Clear paused flag to resume execution"""
        await self._set_meta(thread_id, graph, **{PAUSE_KEY: False})
    
    def cache_graph(self, thread_id: str, graph):
        """Cache graph instance for metadata access"""
        self._app_cache[thread_id] = graph
    
    @log_span("langgraph_workflow_execution", "langgraph_adapter")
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
        """Execute LangGraph workflow using LGRunnerV2 for modern execution"""
        
        # Get execution_id from inputs (set by the central execute_workflow method)
        execution_id = execution_id or inputs.get("execution_id")
        
        if not execution_id:
            raise RuntimeError("execution_id is required for LangGraph workflow execution")
        
        # Create LGRunnerV2 instance for modern execution
        from core.frameworks.langgraph.core.runner.runner import LGRunnerV2
        runner = LGRunnerV2(db_path=".lg_ckpt.sqlite3")
        
        # Prepare inputs for LGRunnerV2
        lg_inputs = self._build_initial_state(inputs, goal, execution_id)
        
        # Attach OTel baggage for deterministic run correlation
        token = attach(baggage.set_baggage("lg.run_id", execution_id)) if execution_id else None
        try:
            # Use LGRunnerV2.stream() for streaming execution
            async for result in runner.stream(
                workflow_name=config.name,
                inputs=lg_inputs,
                thread_id=execution_id,
                interrupt_before=None,
                interrupt_after=None
            ):
                yield result
        finally:
            if token is not None:
                detach(token)
    
    def _build_initial_state(self, inputs: Dict[str, Any], goal: Optional[str], execution_id: str) -> Union[Dict[str, Any], Any]:
        """Build initial state for LangGraph workflow"""
        initial_state = {**inputs, "iteration_count": 0}
        
        if "user_request" in inputs:
            initial_state["user_request"] = inputs["user_request"]
        elif goal:
            initial_state["user_request"] = goal
            
        if goal:
            initial_state["goal"] = goal
            
        initial_state["execution_id"] = execution_id
        initial_state["thread_id"] = execution_id  # Keep for LangGraph compatibility
        
        return initial_state
