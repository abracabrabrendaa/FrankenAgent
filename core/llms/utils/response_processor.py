#!/usr/bin/env python3
"""
LLM Response Processor - Handles response standardization and cost calculation
"""

import logging
from typing import Dict, Any, Optional
from core.llms.utils.costs import estimate_cost

logger = logging.getLogger(__name__)


class LLMResponseProcessor:
    """Processes and normalizes LLM responses"""
    
    @staticmethod
    def process_chat_response(raw: Any, model: str, provider: str, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Process and normalize chat response"""
        # raw should already have tokens extracted by the provider function
        if isinstance(raw, dict):
            tokens_prompt = raw.get("tokens_prompt", 0)
            tokens_completion = raw.get("tokens_completion", 0)
            content = raw.get("content", str(raw))
            response_model = raw.get("model", model)
        else:
            # Fallback for non-dict responses
            tokens_prompt = 0
            tokens_completion = 0
            content = str(raw)
            response_model = model
        
        # Calculate cost using the cost estimation module
        cost_estimate = estimate_cost(provider, model, tokens_prompt, tokens_completion) or 0.0
        
        result = {
            "content": content,
            "model": response_model,
            "provider": provider,
            "tokens_prompt": tokens_prompt,
            "tokens_completion": tokens_completion,
            "tokens_used": tokens_prompt + tokens_completion,
            "cost_estimate": cost_estimate,
            "agent": agent_name
        }

        return result

    @staticmethod
    def process_embedding_response(raw: Any, model: str, provider: str, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Process and normalize embedding response"""
        # Extract embedding and token information
        if isinstance(raw, dict):
            embedding = raw.get("embedding", [])
            tokens_used = raw.get("tokens_used", 0)
            cost_estimate = raw.get("cost_estimate", 0.0)
            response_model = raw.get("model", model)
        else:
            embedding = []
            tokens_used = 0
            cost_estimate = 0.0
            response_model = model
        
        # If no cost estimate provided, calculate it
        if cost_estimate == 0.0:
            cost_estimate = estimate_cost(provider, model, tokens_used, 0) or 0.0
        
        result = {
            "embedding": embedding,
            "model": response_model,
            "provider": provider,
            "tokens_used": tokens_used,
            "cost_estimate": cost_estimate,
            "agent": agent_name
        }

        return result

    @staticmethod
    def ensure_llm_response_dict(raw: Any, model: str, agent_name: str) -> Dict[str, Any]:
        """Ensure response is in standard dictionary format"""
        if isinstance(raw, dict):
            return {
                "content": raw.get("content", str(raw)),
                "model": raw.get("model", model),
                "tokens_used": raw.get("tokens_used"),
                "cost_estimate": raw.get("cost_estimate"),
                "agent": agent_name
            }
        return {
            "content": str(raw),
            "model": model,
            "tokens_used": None,
            "cost_estimate": None,
            "agent": agent_name
        }
