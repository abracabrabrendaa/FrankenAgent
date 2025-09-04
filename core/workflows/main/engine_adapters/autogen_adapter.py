"""
AutoGen engine adapter
Handles all AutoGen-specific workflow execution logic
"""

import time
import asyncio
from typing import Dict, Any, Optional, AsyncGenerator, Union
from core.workflows.main.utils.workflow_config import WorkflowConfig
from core.workflows.main.engine_adapters.base import BaseEngineAdapter
from core.tools.logging.core.decorators import log_span


class AutoGenEngineAdapter(BaseEngineAdapter):
    """Handles AutoGen workflow execution with lazy agent loading"""
    
    @log_span("autogen_workflow_execution", "autogen_adapter")
    async def execute(
        self, 
        config: WorkflowConfig, 
        inputs: Dict[str, Any], 
        goal: Optional[str] = None, 
        execution_id: Optional[str] = None, 
        checkpointer=None, 
        timeout: float = 300.0,
        streaming_manager=None
    ) -> AsyncGenerator[Union[Dict[str, Any], Any], None]:
        """Execute AutoGen workflow using lazy agent loading"""
        
        try:
            # Import AutoGen components
            from core.frameworks.autogen.collaboration.config.collaboration_config import create_collaboration_config
            from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
            from core.frameworks.autogen.core.runner import CMRunner
            
        except ImportError as e:
            raise RuntimeError(f"AutoGen backend not installed: {e}")
        
        # Use lazy resolution instead of pre-loaded agents
        from core.tools.runtime.thread_registry import resolve
        
        # Ensure execution_id is set for lazy resolution
        if not execution_id:
            execution_id = inputs.get("execution_id") or f"{config.name}-{int(time.time() * 1000)}"
        
        # Resolve agents on-demand during execution
        def get_agent(agent_name: str):
            if not execution_id:
                raise RuntimeError("execution_id is required for lazy agent resolution")
            return resolve(execution_id, f"agent.{agent_name}")
        
        # Extract task from inputs
        task = inputs.get("task") or inputs.get("goal") or goal or "Complete the task"
        
        # Session identification - use execution context or fallback
        session_name = config.name  # Human-readable: "round_robin_trio"
        try:
            from core.workflows.utils.ids import get_execution
            session_id = inputs.get("session_id") or get_execution().execution_id
        except RuntimeError:
            # Fallback if not in execution context (runners should set this)
            session_id = inputs.get("session_id") or f"{config.name}-{int(time.time())}"

        # Create AutoGen collaboration config from WorkflowConfig with proper session fields
        # Ensure pattern_type is not None
        pattern_type = config.pattern or "round_robin"  # Default to round_robin if None
        
        autogen_config = create_collaboration_config(
            pattern_type=pattern_type,
            agents=list(config.agents.keys()) if config.agents else [],
            max_turns=config.max_iterations or 6,
            pattern_config=config.agents or {},  # Agent configs become pattern config
            session_name=session_name,  # Human-readable workflow name
            session_id=session_id,      # Unique session identifier
            termination_keywords=["COMPLETE", "DONE", "FINISHED"]
        )
        
        # Create workflow state with lazy agent resolution capability
        # Ensure execution_id is not None
        if not execution_id:
            raise RuntimeError("execution_id is required for workflow state building")
        workflow_state = self._build_workflow_state(task, config, execution_id, get_agent)

        # Create collaboration manager and runner (CollaborationManager owns session state)
        collaboration_manager = EnhancedCollaborationManager(workflow_state, chat_task=task)
        runner = CMRunner(collaboration_manager, autogen_config)
        
        # Execute AutoGen workflow using streaming API
        time.time()
        
        # Stream deltas during execution - fail-fast, no try/catch
        # Use timeout to prevent indefinite hanging
        stream_start = asyncio.get_event_loop().time()
        
        final_result = None
        try:
            async for delta in runner.run_stream(task=task):
                # Check timeout on each iteration
                if asyncio.get_event_loop().time() - stream_start > timeout:
                    raise asyncio.TimeoutError(f"AutoGen workflow execution exceeded {timeout}s timeout")
                
                # Track the final result for workflow completion
                from core.frameworks.autogen.base.task import TaskResult
                if isinstance(delta, TaskResult):
                    final_result = delta
                yield delta
        except Exception:
            import traceback
            traceback.print_exc()
            raise
        
        # Process final result (suppress generic workflow_end banner; collaboration events render)
        if final_result:
            last_response = "AutoGen collaboration completed"
            if final_result.messages:
                last_message = final_result.messages[-1]
                last_response = last_message.to_text() if hasattr(last_message, 'to_text') else str(last_message)
            final_state = {
                "task": task,
                "result": last_response,
                "messages": [msg.to_text() if hasattr(msg, 'to_text') else str(msg) for msg in final_result.messages],
                "stop_reason": final_result.stop_reason,
                "workflow_context": f"AutoGen {config.name} workflow",
                "user_request": task
            }
            # (No workflow_end emit here for AutoGen; display handled by collaboration events)
            yield final_state
            return
    
    def _build_workflow_state(self, task: str, config: WorkflowConfig, execution_id: str, get_agent) -> Dict[str, Any]:
        """Build workflow state with lazy agent resolution capability"""
        
        workflow_state = {
            "input": task,
            "workflow_context": f"AutoGen {config.name} workflow",
            "user_request": task,
            "_collaboration": {},
            "_workflow_agents": None,  # No pre-loaded agents, use lazy resolution
            "_agent_resolver": get_agent,  # Function to resolve agents on-demand
            "_execution_id": execution_id  # Execution ID for agent resolution
        }
        
        return workflow_state
