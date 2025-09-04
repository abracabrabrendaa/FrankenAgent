# core/llms/deepseek_chat.py

import logging
from typing import Optional, Dict, Any
from config import model_registry as models
from core.llms.base.llm_clients import get_deepseek_client

logger = logging.getLogger(__name__)

def chat_with_deepseek(
    prompt: str,
    system: Optional[str] = None,
    model: str = models.DEEPSEEK_MODEL,
    temperature: float = 0.2,
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    """Chat with DeepSeek models, returning raw response with token information"""
    try:
        client = get_deepseek_client()
        
        # Build messages
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        # Make API call
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
        )
        
        # Extract content
        content = (response.choices[0].message.content or "").strip()
        
        # Extract token usage
        usage = getattr(response, "usage", None)
        tokens_prompt = usage.prompt_tokens if usage else 0
        tokens_completion = usage.completion_tokens if usage else 0
        
        # Return structured response
        return {
            "content": content,
            "model": model,
            "tokens_prompt": tokens_prompt,
            "tokens_completion": tokens_completion,
            "tokens_used": tokens_prompt + tokens_completion,
            "provider": "deepseek"
        }
        
    except Exception as e:
        logger.error(f"DeepSeek API call failed: {e}")
        raise
