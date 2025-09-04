"""
TokenStats Handler - Token tracking and context validation
"""

import logging
from collections import defaultdict
from typing import Dict, Any, Optional
# REMOVED: from core.tools.autogen_utils.context_utils import AgentContextTracker

# Model context limits
MODEL_LIMITS = {
    # OpenAI Models
    "gpt-4": 8_192,
    "gpt-4o": 128_000,
    "gpt-4o-mini": 128_000,
    "gpt-3.5-turbo": 16_385,
    "gpt-3.5-turbo-0125": 16_385,
    "gpt-4.1": 128_000,
    
    # Anthropic Claude Models
    "claude-3-haiku-20240307": 200_000,
    "claude-3-sonnet-20240229": 200_000,
    "claude-3-7-sonnet-20250219": 200_000,
    "claude-3-opus-20240229": 200_000,
    "claude-3-5-sonnet-20241022": 200_000,
    
    # DeepSeek Models
    "deepseek-chat": 32_768,
    "codellama/CodeLlama-34b-Instruct-hf": 32_768,
    
    # Kimi/Moonshot Models
    "kimi-k2-0711-preview": 128_000,
    "moonshot-v1-32k": 32_768,
    "moonshot-v1-128k": 131_072,
    
    # Gemini Models
    "gemini-1.5-pro": 1_000_000,
    "gemini-1.5-flash": 1_000_000,
    "gemini-1.5-pro-vision": 1_000_000,
    
    # Local/Ollama Models (estimated limits)
    "gemma:2b": 8_192,
    "phi3:latest": 4_096,
    "tinyllama:latest": 2_048,
    "llama3:8b": 8_192,
    "llama3.1": 8_192,
    "mistral-large-latest": 32_768,
    
    # Fallback for unknown models
    "unknown": 8_192,
}

class TokenStats(logging.Handler):
    """Token tracking and context validation handler"""
    
    def __init__(self, max_agents=1000):
        super().__init__(level=logging.INFO)
        self.max_agents = max_agents
        self.reset()
        # NEW: Individual agent context trackers
        self.agent_contexts: Dict[str, Any] = {}  # Type hint changed to avoid circular import
    
    def reset(self):
        """Reset statistics"""
        self.totals = {"tokens": 0, "cost": 0.0, "calls": 0}
        self.by_agent = defaultdict(lambda: {"tokens": 0, "cost": 0.0, "calls": 0})
    
    def count_tokens(self, text: str, model: str) -> int:
        """Count tokens for given model using tiktoken"""
        try:
            import tiktoken
            # Use tiktoken for accurate counting
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text))
        except (ImportError, KeyError, Exception):
            # Fallback to rough estimate if tiktoken fails
            return int(len(text.split()) * 1.5)
    
    def check_context(self, prompt: str, model: str, emit):
        """Check context limits and log allocation"""
        max_ctx = MODEL_LIMITS.get(model, 128_000)  # fallback
        tokens = self.count_tokens(prompt, model)
        emit("allocation",
             model=model,
             tokens_prompt_est=tokens,
             max_context=max_ctx,
             context_ratio=tokens / max_ctx,
             will_truncate=tokens > max_ctx)
        if tokens > max_ctx:
            raise ValueError(f"Prompt would overflow {model} context window.")
    
    def emit(self, record):
        """Process agent_run events"""
        payload = getattr(record, "payload", {})
        if payload.get("kind") != "agent_run":
            return
        
        agent = payload.get("agent_name", "unknown")
        tokens = (payload.get("tokens_prompt", 0) or 0) + (payload.get("tokens_completion", 0) or 0)
        cost = payload.get("cost_estimate", 0.0) or 0.0
        
        self.totals["tokens"] += tokens
        self.totals["cost"] += cost
        self.totals["calls"] += 1
        
        self.by_agent[agent]["tokens"] += tokens
        self.by_agent[agent]["cost"] += cost
        self.by_agent[agent]["calls"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive token and cost statistics."""
        return {
            "total_tokens": self.totals["tokens"],
            "total_cost": self.totals["cost"],
            "total_calls": self.totals["calls"],
            "agent_breakdown": dict(self.by_agent),
            "status": "active"
        }
    
    def report(self) -> str:
        """Generate a human-readable summary report."""
        stats = self.get_stats()
        
        report_lines = [
            "=== Token Usage Report ===",
            f"Total Tokens: {stats['total_tokens']:,}",
            f"Total Cost: ${stats['total_cost']:.6f}",
            f"Total Calls: {stats['total_calls']}",
            "",
            "By Agent:"
        ]
        
        for agent, data in stats['agent_breakdown'].items():
            report_lines.append(
                f"  {agent}: {data['tokens']:,} tokens, ${data['cost']:.6f}, {data['calls']} calls"
            )
        
        return "\n".join(report_lines)
    
    def reset_stats(self):
        """Reset all statistics to zero."""
        self.totals = {"tokens": 0, "cost": 0.0, "calls": 0}
        self.by_agent.clear()
    
    def get_summary(self):
        """Get summary data"""
        return {"totals": self.totals, "by_agent": dict(self.by_agent)}
    
    # NEW: Agent context management methods
    def register_agent_context(self, agent_name: str, model: str, 
                              max_tokens: int = 128000, truncation_config=None):
        """Register an agent's context tracker"""
        # Import locally to avoid circular dependency
        from core.frameworks.autogen.utils.context_utils import AgentContextTracker
        
        if agent_name not in self.agent_contexts:
            self.agent_contexts[agent_name] = AgentContextTracker(
                agent_name=agent_name, 
                model=model, 
                max_tokens=max_tokens, 
                truncation_config=truncation_config
            )
        return self.agent_contexts[agent_name]
    
    def get_agent_context_tracker(self, agent_name: str):
        """Get agent's context tracker"""
        return self.agent_contexts.get(agent_name)
    
    def track_agent_message(self, agent_name: str, role: str, content: str, 
                           tokens: int = 0, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Track a message for an agent"""
        tracker = self.agent_contexts.get(agent_name)
        if tracker:
            tracker.add_message(role, content, tokens, metadata)
    
    def get_agent_context_analysis(self, agent_name: str) -> Dict[str, Any]:
        """Get agent's context analysis"""
        tracker = self.agent_contexts.get(agent_name)
        if not tracker:
            return {"error": f"No context tracker found for agent: {agent_name}"}
        
        return tracker.get_context_analysis() 