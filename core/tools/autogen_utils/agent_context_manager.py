"""
Agent Context Manager - Utility for individual agent context tracking.
Agents can use this without polluting BaseAgent.
"""

from typing import Dict, Any, Optional, cast, List
from core.tools.autogen_utils.context_utils import AgentContextTracker, TruncationConfig
from core.tools.logging.manager import get_logger

class AgentContextManager:
    """
    Utility class for managing individual agent context tracking.
    Agents can use this without polluting BaseAgent.
    """
    
    def __init__(self, agent_name: str, model: str, max_tokens: int = 128000,
                 truncation_config: Optional[TruncationConfig] = None):
        self.agent_name = agent_name
        self.model = model
        self.max_tokens = max_tokens
        
        # Get TokenStats from logging system (following system pattern)
        logger = get_logger()
        self.token_stats = None
        for handler in logger.handlers:
            if hasattr(handler, 'register_agent_context'):  # TokenStats has this method
                self.token_stats = cast(Any, handler)  # Type cast to avoid linter errors
                break
        
        if not self.token_stats:
            raise RuntimeError("TokenStats handler not found in logging system")
        
        # Register agent context with truncation config
        self.context_tracker = self.token_stats.register_agent_context(
            agent_name, model, max_tokens, truncation_config
        )
    
    def track_llm_call(self, prompt: str, response: Any, 
                      overrides: Optional[Dict[str, Any]] = None) -> None:
        """Track a complete LLM call (prompt + response)"""
        if not self.token_stats:
            return
            
        # Track prompt
        prompt_tokens = self.token_stats.count_tokens(prompt, self.model)
        self.token_stats.track_agent_message(
            self.agent_name, "user", prompt, prompt_tokens,
            {"overrides": overrides}
        )
        
        # Handle different response formats
        if isinstance(response, dict):
            # Dictionary response (from LLMRouter)
            content = response.get("content", str(response))
            completion_tokens = response.get("tokens_completion", 0)
            metadata = {
                "model": response.get("model"), 
                "provider": response.get("provider")
            }
        else:
            # String response (from BaseAgent._call_llm)
            content = str(response)
            completion_tokens = self.token_stats.count_tokens(content, self.model)
            metadata = {}
        
        self.token_stats.track_agent_message(
            self.agent_name, "assistant", content, completion_tokens, metadata
        )
    
    async def track_llm_call_async(self, prompt: str, response: Any, 
                                 overrides: Optional[Dict[str, Any]] = None) -> None:
        """Async version of LLM call tracking"""
        # For now, just call sync version - can be optimized later
        self.track_llm_call(prompt, response, overrides)
    
    def get_context_analysis(self) -> Dict[str, Any]:
        """Get comprehensive context analysis"""
        return self.context_tracker.get_context_analysis()
    
    async def get_context_analysis_async(self) -> Dict[str, Any]:
        """Async version of context analysis"""
        return await self.context_tracker.get_context_analysis_async()
    
    def get_full_context_analysis(self, agent_name: str, last_llm_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Get comprehensive context analysis including LLM metadata"""
        from core.tools.logging.token_handler import MODEL_LIMITS
        
        # Get agent context analysis
        agent_context = self.context_tracker.get_context_analysis()
        
        # Get LLM metadata analysis
        model = last_llm_metadata.get("model", "unknown")
        max_context = MODEL_LIMITS.get(model, 128_000)
        
        prompt_tokens = last_llm_metadata.get("tokens_prompt", 0)
        completion_tokens = last_llm_metadata.get("tokens_completion", 0)
        total_tokens = prompt_tokens + completion_tokens
        
        # Calculate utilization percentage
        context_utilization = (total_tokens / max_context) * 100 if max_context > 0 else 0
        tokens_remaining = max_context - total_tokens
        
        llm_analysis = {
            "agent_name": agent_name,
            "model": model,
            "provider": last_llm_metadata.get("provider", "unknown"),
            "max_context_window": max_context,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens_used": total_tokens,
            "context_utilization_percent": round(context_utilization, 2),
            "tokens_remaining": max(0, tokens_remaining),
            "cost_estimate": last_llm_metadata.get("cost_estimate", 0.0),
            "last_call_timestamp": last_llm_metadata.get("timestamp", None)
        }
        
        # Combine both analyses
        return {
            **llm_analysis,
            "agent_context": agent_context,
            "context_overflow": agent_context.get("context_overflow", False)
        }
    
    async def get_full_context_analysis_async(self, agent_name: str, last_llm_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Async version of full context analysis"""
        # For now, just call sync version - can be optimized later
        return self.get_full_context_analysis(agent_name, last_llm_metadata)
    
    def estimate_memory_tokens(self, query: str, max_memories: int = 5) -> int:
        """Estimate memory injection tokens"""
        return self.context_tracker.estimate_memory_injection_tokens(query, max_memories)
    
    async def estimate_memory_tokens_async(self, query: str, max_memories: int = 5) -> int:
        """Async version of memory token estimation"""
        return await self.context_tracker.estimate_memory_injection_tokens_async(query, max_memories)
    
    def should_truncate_context(self, new_tokens: int) -> bool:
        """Check if adding tokens would overflow context"""
        return self.context_tracker.should_truncate_context(new_tokens)
    
    def get_smart_truncated_messages(self, max_tokens: Optional[int] = None) -> list:
        """Get smart truncated messages using middle-removal strategy"""
        return self.context_tracker.get_smart_truncated_messages(max_tokens)
    
    async def get_smart_truncated_messages_async(self, max_tokens: Optional[int] = None) -> list:
        """Async version of smart truncated messages"""
        return await self.context_tracker.get_smart_truncated_messages_async(max_tokens)
    
    def clear_context(self) -> None:
        """Clear agent's context"""
        self.context_tracker.clear_context()
    
    async def clear_context_async(self) -> None:
        """Async version of context clearing"""
        await self.context_tracker.clear_context_async()
    
    def get_recent_messages(self, max_tokens: Optional[int] = None):
        """Get recent messages within token limit"""
        return self.context_tracker.get_recent_messages(max_tokens)
    
    async def get_recent_messages_async(self, max_tokens: Optional[int] = None):
        """Async version of recent messages retrieval"""
        return await self.context_tracker.get_recent_messages_async(max_tokens)
    
    async def get_messages_async(self):
        """Async version of message retrieval"""
        return await self.context_tracker.get_messages_async()
    
    # AutoGen Chat Integration Hooks (Lightweight)
    def prepare_for_chat_mode(self) -> None:
        """Prepare agent context for chat-style interaction (copied from AutoGen)"""
        # Reset context for chat mode - keep system messages only
        system_messages = [msg for msg in self.context_tracker.messages if msg.role == "system"]
        self.context_tracker.messages = system_messages
        self.context_tracker.total_tokens = sum(msg.tokens for msg in system_messages)
    
    def handle_chat_turn(self, user_message: str, agent_response: str) -> None:
        """Handle a complete chat turn (copied from AutoGen patterns)"""
        # Track user message
        user_tokens = self.token_stats.count_tokens(user_message, self.model) if self.token_stats else 0
        self.context_tracker.add_message("user", user_message, user_tokens)
        
        # Track agent response
        response_tokens = self.token_stats.count_tokens(agent_response, self.model) if self.token_stats else 0
        self.context_tracker.add_message("assistant", agent_response, response_tokens)
    
    def get_chat_context(self) -> List[Dict[str, Any]]:
        """Get context in AutoGen chat format (copied from AutoGen)"""
        return [self.context_tracker.to_autogen_message(msg) for msg in self.context_tracker.messages]