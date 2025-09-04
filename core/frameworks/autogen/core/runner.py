"""
CMRunner - TaskRunner implementation for CollaborationManager

This module provides a TaskRunner wrapper that bridges AutoGen's interface
to our existing CollaborationManager, enabling AutoGen Teams to use our
collaboration system without modifying the core CollaborationManager.
"""

from typing import AsyncGenerator, Dict, Any, Optional, Sequence, TYPE_CHECKING
from core.frameworks.autogen.base.task import TaskRunner, TaskResult
from core.frameworks.autogen.comms.messages import TextMessage, BaseAgentEvent, BaseChatMessage
from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.core.streaming import CMTranslator
from core.frameworks.autogen.collaboration.config import CollaborationConfig, create_collaboration_config
from core.workflows.utils.ids import new_execution, exec_scope
from core.frameworks.autogen.collaboration.constants import PUMP_INTERVAL_MS, ERROR_COLLABORATION, ERROR_NO_RESPONSE


if TYPE_CHECKING:
    from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager


class CMRunner(TaskRunner):
    """
    TaskRunner implementation that wraps CollaborationManager for AutoGen Teams.
    
    This wrapper converts AutoGen's TaskRunner interface to our existing
    CollaborationManager, providing seamless integration without modifying
    the core collaboration system.
    """
    
    def __init__(self, collaboration_manager: "EnhancedCollaborationManager", config: Dict[str, Any] | CollaborationConfig):
        """
        Initialize CMRunner with EnhancedCollaborationManager and configuration.
        
        Args:
            collaboration_manager: EnhancedCollaborationManager instance
            config: Collaboration configuration (dict or CollaborationConfig)
        """
        # Initialize logging system to ensure handlers exist
        from core.tools.logging.core.manager import get_logger
        get_logger()
        
        self.cm = collaboration_manager
        # Normalize config to CollaborationConfig
        self.config = (config if isinstance(config, CollaborationConfig)
                      else create_collaboration_config(**config))
        self._current_task: Optional[str] = None
        self._task_messages: list[BaseChatMessage] = []
        self._task_messages_emitted = False
        self._last_history_len = 0
        
        # Runner is stateless regarding sessions; CollaborationManager owns sessions
        
        # Simple wrapper - let workflow executor handle everything
        self.translator = CMTranslator()

    async def run(
        self,
        *,
        task: str | BaseChatMessage | Sequence[BaseChatMessage] | None = None,
        cancellation_token: CancellationToken | None = None,
        output_task_messages: bool = True,
    ) -> TaskResult:
        """
        Run collaboration task using EnhancedCollaborationManager.
        
        Args:
            task: Task to run (string, message, or sequence of messages)
            cancellation_token: Cancellation token for graceful interruption
            output_task_messages: Whether to include task messages in result
            
        Returns:
            TaskResult: Result containing messages and stop reason
        """
        try:
            # Create new execution context
            ids = new_execution()
            
            with exec_scope(ids):
                # Use robust CMTranslator to merge task with existing workflow state
                # This preserves all context while adding task-specific information
                wf_state = self.translator.task_to_state(task, existing_state=self.cm.state)
                
                # Setup collaboration with agent instances
                await self.cm.setup_collaboration(self.config.to_session_state())
                
                # Delegate to collaboration manager
                result = await self.cm.run_collaboration_step(wf_state, self.config.to_session_state())
                
                # Convert result to TaskResult
                messages = [TextMessage(content=str(result.get("response", ERROR_NO_RESPONSE)), source="system")]
                return TaskResult(messages=messages, stop_reason="completed")
            
        except Exception as e:
            # Handle errors gracefully
            error_msg = TextMessage(content=ERROR_COLLABORATION.format(str(e)), source="system")
            return TaskResult(messages=[error_msg], stop_reason=f"error: {str(e)}")
    
    async def run_stream(
        self,
        *,
        task: str | BaseChatMessage | Sequence[BaseChatMessage] | None = None,
        cancellation_token: CancellationToken | None = None,
        output_task_messages: bool = True,
        pump_interval_ms: Optional[int] = None,
    ) -> AsyncGenerator[BaseAgentEvent | BaseChatMessage | TaskResult, None]:
        """
        Run collaboration task with streaming support.
        
        Args:
            task: Task to run
            cancellation_token: Cancellation token
            output_task_messages: Whether to include task messages
            pump_interval_ms: Pump interval in milliseconds (default: PUMP_INTERVAL_MS)
            
        Yields:
            Messages and final TaskResult
        """
        try:
            # Create new execution context
            ids = new_execution()
            
            with exec_scope(ids):
                # Use robust CMTranslator to merge task with existing workflow state
                # This preserves all context while adding task-specific information
                wf_state = self.translator.task_to_state(task, existing_state=self.cm.state)
                
                # Setup collaboration with agent instances
                await self.cm.setup_collaboration(self.config.to_session_state())
                
                # Delegate multi-turn streaming to conversation helper
                from core.frameworks.autogen.base.conversation import stream_conversation
                async for item in stream_conversation(
                    self.cm,
                    self.config,
                    wf_state,
                    cancellation_token=cancellation_token,
                    pump_interval_ms=pump_interval_ms or PUMP_INTERVAL_MS,
                    default_interval_ms=PUMP_INTERVAL_MS,
                ):
                    yield item
            
        except Exception as e:
            # Handle errors gracefully
            import traceback
            traceback.print_exc()
            error_msg = TextMessage(content=ERROR_COLLABORATION.format(str(e)), source="system")
            yield TaskResult(messages=[error_msg], stop_reason=f"error: {str(e)}")
    
    def _is_streaming_supported(self) -> bool:
        """
        Check if streaming is supported for the current configuration.
        
        Streaming is now the default execution model.
        """
        # Always return True - let collaboration manager handle streaming
        return True

if __name__ == "__main__":
    # Ensure clean logging state for CLI only
    import logging
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    
    # CLI entry point for AutoGen compatibility
    import argparse
    
    parser = argparse.ArgumentParser(description="AutoGen Compatibility Runner")
    parser.add_argument("task", help="Task to execute")
    parser.add_argument("--config", help="Configuration file path")
    
    args = parser.parse_args()
    
    # TODO: Implement CLI logic for AutoGen compatibility
    print(f"AutoGen compatibility runner - Task: {args.task}")
    print("CLI implementation pending...") 