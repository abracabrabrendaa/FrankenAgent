"""
Debug Manager for unified logging system

Provides structured debug logging with categorization and context.
Replaces scattered debug patterns with consistent, categorized logging.
"""

from core.tools.logging.core.manager import get_logger
from core.tools.logging.utils.context import get_current_context

class DebugManager:
    """Unified debug façade with categorization and structured context"""
    
    def __init__(self):
        self._enabled = None  # Will be evaluated on each call
        
    @property
    def enabled(self) -> bool:
        """Read live log level from unified config (same source as console gating)."""
        try:
            from core.tools.logging.config.config import UnifiedLoggingConfig
            level = UnifiedLoggingConfig.from_env().log_level
            return str(level).upper() == "DEBUG"
        except Exception:
            return False
        
    def _emit_debug(self, message: str, category: str, **context):
        """Helper method to emit debug events with context injection"""
        if not self.enabled:
            return
            
        try:
            # Get current context and merge with provided context
            current_context = get_current_context()
            merged_context = {**current_context, **context}
            
            logger = get_logger()
            logger.emit("debug", 
                       message=message,
                       category=category,
                       **merged_context)
        except Exception as e:
            # Debug logging should never break the main flow
            # Log to stderr as fallback, but don't re-raise
            import sys
            print(f"[DEBUG ERROR] Failed to emit debug event: {e}", file=sys.stderr)
    
    def log(self, message: str, category: str = "general", **context):
        """Structured debug logging"""
        self._emit_debug(message, category, **context)
    
    def token_usage(self, prompt_tokens: int, completion_tokens: int, model: str, **context):
        """Specialized token usage debug"""
        self._emit_debug(
            message="Token usage",
            category="tokens",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            model=model,
            **context
        )
    
    def tool_execution(self, tool_name: str, input_keys: list, output_keys: list, **context):
        """Specialized tool execution debug"""
        self._emit_debug(
            message="Tool execution",
            category="tool",
            tool_name=tool_name,
            input_keys=input_keys,
            output_keys=output_keys,
            **context
        )
    
    def workflow_state(self, workflow_name: str, node_count: int, current_node: str, **context):
        """Specialized workflow state debug"""
        self._emit_debug(
            message="Workflow state",
            category="workflow",
            workflow_name=workflow_name,
            node_count=node_count,
            current_node=current_node,
            **context
        )
    
    def agent_state(self, agent_name: str, model: str, task: str, **context):
        """Specialized agent state debug"""
        self._emit_debug(
            message="Agent state",
            category="agent",
            agent_name=agent_name,
            model=model,
            task=task,
            **context
        )

    def prompt_context(self, agent_name: str, prompt: str, **optional_fields):
        """Centralized prompt context emission (debug-only).
        Accepts optional fields like model, provider, mode, session_id, turn_number, etc.
        """
        self._emit_debug(
            message="Prompt context",
            category="prompt_context",
            agent_name=agent_name,
            length=len(prompt) if isinstance(prompt, str) else None,
            prompt=prompt,
            **optional_fields,
        )

# Singleton
debug = DebugManager() 