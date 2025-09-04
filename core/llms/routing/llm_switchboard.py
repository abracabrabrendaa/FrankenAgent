#!/usr/bin/env python3
"""
LLM Switchboard - Unified entry point for all LLM operations

Provides a single interface that routes requests based on operation type
and then delegates to the appropriate router component for provider selection.
Implements two-level routing: operation → router, router → provider.
"""

from typing import Optional, Dict, Any, AsyncGenerator, Union

from core.llms.routing.llm_router import LLMRouter
from core.tools.logging.core.manager import get_logger


class LLMSwitchboard:
    """
    Unified LLM switchboard with two-level routing.
    
    Level 1: Operation routing (chat/embed/stream) → Router selection
    Level 2: Provider routing (profile) → Provider selection
    """
    
    def __init__(self):
        """Initialize switchboard with router components"""
        self.chat_router = LLMRouter()
        self.logger = get_logger()
    
    def call(self, agent_name: str, content: str, operation: str = "chat",
             context: Optional[str] = None, overrides: Optional[dict] = None, session_id: Optional[str] = None) -> Union[Dict[str, Any], AsyncGenerator[Dict[str, Any], None]]:
        """
        SINGLE entry point for all LLM operations.
        
        Args:
            agent_name: Name of the agent making the request
            content: Text to process (prompt for chat/stream, text for embed)
            operation: Operation type - "chat", "embed", or "stream"
            context: Optional system context for chat/stream operations
            overrides: Optional configuration overrides
            session_id: Optional session ID for telemetry tracking
            
        Returns:
            Dict for chat/embed, AsyncGenerator for stream
        """
        self.logger.emit("llm_switchboard", operation=operation, agent_name=agent_name)
        
        # Level 1: Router Selection based on operation
        if operation == "chat":
            return self.chat_with_telemetry(agent_name, content, context, overrides)
        elif operation == "embed":
            return self.chat_router.embed(agent_name, content, overrides)
        elif operation == "stream":
            return self.stream_with_telemetry(agent_name, content, context, overrides, session_id)
        else:
            raise ValueError(f"Unknown operation: {operation}. Must be 'chat', 'embed', or 'stream'")
    
    async def collect(self, agent_name: str, prompt: str, context: Optional[str] = None, overrides: Optional[dict] = None, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Run stream + collect into a single string. Always emits llm_response.
        Use this when you don't need incremental chunks but want guaranteed telemetry.
        """
        # Emit llm_switchboard event first (like call() does)
        self.logger.emit("llm_switchboard", operation="stream", agent_name=agent_name)
        
        buf = []
        async for chunk in self.stream(agent_name, prompt, context, overrides, session_id):
            # Handle both string chunks and dict chunks with text field
            if isinstance(chunk, str):
                buf.append(chunk)
            elif isinstance(chunk, dict):
                text = chunk.get("text", "")
                if text:
                    buf.append(text)
            else:
                buf.append(str(chunk))
        
        return {"content": "".join(buf)}
    
    def _route_to_streaming(self, agent_name: str, prompt: str, context: Optional[str] = None, 
                           overrides: Optional[dict] = None, session_id: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Route streaming request to streaming router"""
        # Import here to avoid circular imports
        from core.llms.routing.streaming_router import stream_model_events_with_telemetry
        
        # Build task string with context if provided
        task = prompt
        if context:
            task = f"{context}\n\n{prompt}"
        
        return stream_model_events_with_telemetry(agent_name=agent_name, task=task, overrides=overrides, session_id=session_id)
    
    # Convenience methods for backward compatibility (optional)
    def chat(self, agent_name: str, prompt: str, context: Optional[str] = None, 
             overrides: Optional[dict] = None) -> Dict[str, Any]:
        """Convenience method for chat operations"""
        return self.chat_with_telemetry(agent_name, prompt, context, overrides)
    
    def embed(self, agent_name: str, text: str, overrides: Optional[dict] = None) -> Dict[str, Any]:
        """Convenience method for embedding operations"""
        return self.chat_router.embed(agent_name, text, overrides)
    
    def stream(self, agent_name: str, prompt: str, context: Optional[str] = None,
              overrides: Optional[dict] = None, session_id: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Convenience method for streaming that STILL goes through telemetry.
        NOTE: returns the async generator from stream_with_telemetry.
        """
        return self.stream_with_telemetry(agent_name, prompt, context, overrides, session_id)
    
    def get_available_providers(self) -> list[str]:
        """Get list of available LLM providers"""
        from core.llms.base.provider_factory import LLMProviderFactory
        return LLMProviderFactory.get_available_chat_providers()
    
    def get_agent_profile(self, agent_name: str, overrides: Optional[dict] = None) -> Dict[str, Any]:
        """Get agent configuration profile"""
        from core.llms.utils.config_manager import LLMConfigManager
        return LLMConfigManager.get_profile(agent_name, overrides)
    
    def _emit_chat_telemetry(self, agent_name: str, result: Dict[str, Any]) -> None:
        """Emit telemetry for chat operations"""
        # normalize
        model = result.get("model")
        prov = result.get("provider")
        tp = int(result.get("tokens_prompt", 0))
        tc = int(result.get("tokens_completion", 0))
        cost = float(result.get("cost_estimate", 0.0))

        # single central emission
        self.logger.emit(
            "llm_response",
            agent_name=agent_name,
            model=model,
            provider=prov,
            status="success",
            tokens_prompt=tp,
            tokens_completion=tc,
            cost_estimate=cost,
        )
    

    
    def chat_with_telemetry(self, agent_name: str, prompt: str, context: Optional[str] = None, 
                           overrides: Optional[dict] = None, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Chat operation with centralized telemetry emission"""
        raw = self.chat_router.call(agent_name, prompt, context, overrides)
        self._emit_chat_telemetry(agent_name, raw)
        return raw
    
    async def stream_with_telemetry(self, agent_name: str, prompt: str, context: Optional[str] = None,
                                  overrides: Optional[dict] = None, session_id: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream operation with telemetry handled by the telemetry tap"""
        # Telemetry is now handled automatically by the telemetry tap in stream_model_events_with_telemetry
        async for part in self._route_to_streaming(agent_name, prompt, context, overrides, session_id):
            yield part


# Convenience function for quick access
def get_llm_switchboard() -> LLMSwitchboard:
    """Get a configured LLM switchboard instance"""
    return LLMSwitchboard()
