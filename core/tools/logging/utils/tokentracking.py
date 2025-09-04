#!/usr/bin/env python3
"""
Token Tracking Utilities - Track token usage and costs across LLM calls
"""

from typing import Dict, Any
from core.llms.response_processor import LLMResponseProcessor
from core.tools.logging.core.manager import get_logger
from core.tools.logging.utils.workflow_token_tracker import record_workflow_agent_run

logger = get_logger()

class TokenTrackingOrchestrator:
    """
    Token Tracking Orchestrator - Handles token tracking and cost calculation.
    
    This system handles:
    - Token tracking for agent runs
    - Cost calculation for LLM usage
    - Integration with unified logging system
    """
    
    def __init__(self):
        # Token tracking orchestration only
        pass
    
    def track_tokens(self, data: Dict[str, Any]) -> None:
        """Track tokens using existing token tracker and emit agent_run event"""
        context = data.get("context", {})
        result = data.get("result", {})
        
        if not result:
            return
        
        tokens_prompt = result.get("tokens_prompt")
        tokens_completion = result.get("tokens_completion")
        
        if tokens_prompt and tokens_completion:
            agent_name = context.get("agent", "unknown")
            model = result.get("model", "unknown")
            provider = result.get("provider", "unknown")
            cost_estimate = result.get("cost_estimate", 0.0)
            
            # Use existing record_workflow_agent_run function
            record_workflow_agent_run(
                agent_name=agent_name,
                tokens_prompt=tokens_prompt,
                tokens_completion=tokens_completion,
                cost_estimate=cost_estimate,
                model=model,
                provider=provider
            )
            
            # Also emit agent_run event for unified logging system
            logger = get_logger()
            logger.emit("agent_run",
                       agent_name=agent_name,
                       tokens_prompt=tokens_prompt,
                       tokens_completion=tokens_completion,
                       cost_estimate=cost_estimate,
                       model=model,
                       success=result.get("success", True),
                       task=result.get("task"),
                       output_preview=result.get("output_preview"),
                       duration_ms=result.get("duration_ms", 0),
                       error=result.get("error"))
    
    def calculate_costs(self, data: Dict[str, Any]) -> None:
        """Calculate costs if not already calculated"""
        result = data.get("result", {})
        
        if not result or result.get("cost_estimate"):
            return  # Already calculated or no data
        
        tokens_prompt = result.get("tokens_prompt")
        tokens_completion = result.get("tokens_completion")
        model = result.get("model")
        provider = result.get("provider")
        
        if tokens_prompt and tokens_completion and model and provider:
            cost_estimate = self.estimate_cost_for_tokens(provider, model, tokens_prompt, tokens_completion)
            result["cost_estimate"] = cost_estimate

    def estimate_cost_for_tokens(self, provider: str, model: str, tokens_prompt: int, tokens_completion: int) -> float:
        """Estimate cost for given token usage using response processor for consistency"""
        raw_response = {
            "tokens_prompt": tokens_prompt,
            "tokens_completion": tokens_completion,
            "content": "token_tracking",
            "model": model
        }
        processed_response = LLMResponseProcessor.process_chat_response(
            raw_response, model, provider, "token_tracker"
        )
        return processed_response.get("cost_estimate", 0.0)


# Global instance
token_tracking_orchestrator = TokenTrackingOrchestrator() 