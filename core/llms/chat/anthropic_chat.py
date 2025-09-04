# core/llms/anthropic_chat.py

import logging
from typing import Optional, Dict, Any
from config import model_registry as models
from core.llms.base.llm_clients import get_anthropic_client

logger = logging.getLogger(__name__)

def chat_with_claude(
    prompt: str,
    system: Optional[str] = None,
    model: str = models.CLAUDE_MODEL,
    temperature: float = 0.2,
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    """Chat with Anthropic Claude models, returning raw response with token information"""
    try:
        client = get_anthropic_client()
        
        # Prepare kwargs for create call
        create_kwargs = {
            "model": model,
            "max_tokens": 4000,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        # Only add system if it exists
        if system:
            create_kwargs["system"] = system
        
        # Make API call
        response = client.messages.create(**create_kwargs)
        
        # Extract content
        content = (response.content[0].text or "").strip()
        
        # Extract token usage
        usage = getattr(response, "usage", None)
        tokens_prompt = usage.input_tokens if usage else 0
        tokens_completion = usage.output_tokens if usage else 0
        
        # Return structured response
        return {
            "content": content,
            "model": model,
            "tokens_prompt": tokens_prompt,
            "tokens_completion": tokens_completion,
            "tokens_used": tokens_prompt + tokens_completion,
            "provider": "claude"
        }
        
    except Exception as e:
        logger.error(f"Anthropic API call failed: {e}")
        raise
