"""
Essential context utilities copied from AutoGen for individual agent context tracking.
Provides context management without external dependencies.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import asyncio

@dataclass
class TruncationConfig:
    """Configuration for smart context truncation"""
    preserve_system_messages: int = 2  # Number of system messages to preserve
    preserve_recent_messages: int = 3  # Number of recent messages to preserve
    strategy: str = "middle_removal"   # "middle_removal" | "priority_based" | "simple_end"
    priority_weights: Dict[str, float] = field(default_factory=lambda: {
        "system": 1.0,
        "user": 0.8,
        "assistant": 0.7,
        "memory": 0.6
    })

@dataclass
class ContextMessage:
    """Simple message structure for agent context tracking"""
    role: str
    content: str
    timestamp: datetime
    tokens: int = 0
    metadata: Optional[Dict[str, Any]] = None

class AgentContextTracker:
    """
    Individual agent context tracker - prepares for AutoGen chat integration.
    
    This tracks:
    1. Agent's conversation history
    2. Token usage per message
    3. Context window utilization
    4. Memory injection tracking
    5. Smart truncation with middle-message removal
    """
    
    def __init__(self, agent_name: str, model: str, max_tokens: int = 128000, 
                 truncation_config: Optional[TruncationConfig] = None):
        self.agent_name = agent_name
        self.model = model
        self.max_tokens = max_tokens
        self.messages: List[ContextMessage] = []
        self.total_tokens = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.memory_tokens = 0
        self.truncation_config = truncation_config or TruncationConfig()
        
    def add_message(self, role: str, content: str, tokens: int = 0, 
                   metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a message to the agent's context"""
        message = ContextMessage(
            role=role,
            content=content,
            timestamp=datetime.now(),
            tokens=tokens,
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.total_tokens += tokens
        
        # Track by role
        if role == "user":
            self.prompt_tokens += tokens
        elif role == "assistant":
            self.completion_tokens += tokens
        elif role == "memory":
            self.memory_tokens += tokens
    
    async def add_message_async(self, role: str, content: str, tokens: int = 0, 
                               metadata: Optional[Dict[str, Any]] = None) -> None:
        """Async version of add_message for performance optimization"""
        # For now, just call sync version - can be optimized later
        self.add_message(role, content, tokens, metadata)
    
    def get_context_analysis(self) -> Dict[str, Any]:
        """Get comprehensive context analysis for this agent"""
        utilization = (self.total_tokens / self.max_tokens) * 100 if self.max_tokens > 0 else 0
        tokens_remaining = self.max_tokens - self.total_tokens
        
        return {
            "agent_name": self.agent_name,
            "model": self.model,
            "max_context_window": self.max_tokens,
            "total_tokens": self.total_tokens,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "memory_tokens": self.memory_tokens,
            "context_utilization_percent": round(utilization, 2),
            "tokens_remaining": max(0, tokens_remaining),
            "message_count": len(self.messages),
            "last_message": self.messages[-1].timestamp.isoformat() if self.messages else None,
            "context_overflow": self.total_tokens > self.max_tokens
        }
    
    async def get_context_analysis_async(self) -> Dict[str, Any]:
        """Async version of context analysis"""
        return self.get_context_analysis()
    
    def estimate_memory_injection_tokens(self, query: str, max_memories: int = 5) -> int:
        """Estimate tokens for memory injection (placeholder)"""
        # Simple estimation: query length + estimated memory overhead
        base_tokens = len(query.split()) * 1.5
        memory_overhead = max_memories * 50  # ~50 tokens per memory
        return int(base_tokens + memory_overhead)
    
    async def estimate_memory_injection_tokens_async(self, query: str, max_memories: int = 5) -> int:
        """Async version of memory token estimation"""
        return self.estimate_memory_injection_tokens(query, max_memories)
    
    def should_truncate_context(self, new_tokens: int) -> bool:
        """Check if adding new tokens would overflow context"""
        return (self.total_tokens + new_tokens) > self.max_tokens
    
    def _calculate_message_priority(self, message: ContextMessage, index: int, total: int) -> float:
        """
        Calculate priority score for message retention.
        Higher score = more likely to be kept during truncation.
        """
        config = self.truncation_config
        
        # Base priority from role
        base_priority = config.priority_weights.get(message.role, 0.5)
        
        # System messages get highest priority
        if message.role == "system":
            return 1.0
        
        # Recent messages get higher priority
        if index >= total - config.preserve_recent_messages:
            return base_priority + 0.2
        
        # Early messages (system context) get higher priority
        if index < config.preserve_system_messages:
            return base_priority + 0.1
        
        # Middle messages get lower priority
        return base_priority
    
    def get_smart_truncated_messages(self, max_tokens: Optional[int] = None) -> List[ContextMessage]:
        """
        Smart truncation that removes middle messages when context overflows.
        Preserves system messages, recent messages, and important context.
        """
        if not max_tokens:
            return self.messages
        
        config = self.truncation_config
        messages = self.messages.copy()
        current_tokens = sum(msg.tokens for msg in messages)
        
        # If we're under the limit, no truncation needed
        if current_tokens <= max_tokens:
            return messages
        
        # Strategy: Keep system messages, keep recent messages, remove from middle
        while current_tokens > max_tokens and len(messages) > 0:
            if config.strategy == "middle_removal":
                # AutoGen-style middle removal
                middle_index = len(messages) // 2
                
                # Don't remove system messages or recent messages
                if middle_index < config.preserve_system_messages:
                    middle_index = config.preserve_system_messages
                elif middle_index >= len(messages) - config.preserve_recent_messages:
                    middle_index = len(messages) - config.preserve_recent_messages - 1
                
                # Ensure we don't go out of bounds
                if middle_index < 0 or middle_index >= len(messages):
                    break
                
                # Remove middle message
                removed_message = messages.pop(middle_index)
                current_tokens -= removed_message.tokens
                
            elif config.strategy == "priority_based":
                # Priority-based removal
                priorities = [(i, self._calculate_message_priority(msg, i, len(messages))) 
                            for i, msg in enumerate(messages)]
                priorities.sort(key=lambda x: x[1])  # Sort by priority (lowest first)
                
                # Remove lowest priority message (but preserve system and recent)
                for index, priority in priorities:
                    if (index >= config.preserve_system_messages and 
                        index < len(messages) - config.preserve_recent_messages):
                        removed_message = messages.pop(index)
                        current_tokens -= removed_message.tokens
                        break
                else:
                    # If we can't remove any more, break
                    break
                    
            else:  # "simple_end"
                # Simple end truncation (fallback)
                removed_message = messages.pop(0)
                current_tokens -= removed_message.tokens
        
        return messages
    
    async def get_smart_truncated_messages_async(self, max_tokens: Optional[int] = None) -> List[ContextMessage]:
        """Async version of smart truncation"""
        return self.get_smart_truncated_messages(max_tokens)
    
    def get_recent_messages(self, max_tokens: Optional[int] = None) -> List[ContextMessage]:
        """Get recent messages within token limit (legacy method)"""
        if not max_tokens:
            return self.messages
        
        # Use smart truncation instead of simple end truncation
        return self.get_smart_truncated_messages(max_tokens)
    
    async def get_recent_messages_async(self, max_tokens: Optional[int] = None) -> List[ContextMessage]:
        """Async version of recent messages retrieval"""
        return self.get_recent_messages(max_tokens)
    
    def clear_context(self) -> None:
        """Clear agent's context"""
        self.messages.clear()
        self.total_tokens = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.memory_tokens = 0
    
    async def clear_context_async(self) -> None:
        """Async version of context clearing"""
        self.clear_context()
    
    async def get_messages_async(self) -> List[ContextMessage]:
        """Async version of message retrieval"""
        return self.messages.copy()
    
    # AutoGen Chat Integration Hooks (Lightweight)
    def to_autogen_message(self, context_message: ContextMessage) -> Dict[str, Any]:
        """Convert our ContextMessage to AutoGen message format (copied from AutoGen)"""
        return {
            "role": context_message.role,
            "content": context_message.content,
            "timestamp": context_message.timestamp.isoformat(),
            "tokens": context_message.tokens,
            "metadata": context_message.metadata or {}
        }
    
    def from_autogen_message(self, autogen_message: Dict[str, Any]) -> ContextMessage:
        """Convert AutoGen message to our ContextMessage format (copied from AutoGen)"""
        return ContextMessage(
            role=autogen_message.get("role", "user"),
            content=autogen_message.get("content", ""),
            timestamp=datetime.fromisoformat(autogen_message.get("timestamp", datetime.now().isoformat())),
            tokens=autogen_message.get("tokens", 0),
            metadata=autogen_message.get("metadata", {})
        )
    
    def prepare_chat_context(self, messages: List[Dict[str, Any]]) -> List[ContextMessage]:
        """Prepare context for chat-style interaction (copied from AutoGen patterns)"""
        return [self.from_autogen_message(msg) for msg in messages]
    
    def prepare_for_chat_mode(self) -> None:
        """Prepare agent context for chat-style interaction (copied from AutoGen)"""
        # Reset context for chat mode - keep system messages only
        system_messages = [msg for msg in self.messages if msg.role == "system"]
        self.messages = system_messages
        self.total_tokens = sum(msg.tokens for msg in system_messages)
        # Reset other token counters
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.memory_tokens = 0