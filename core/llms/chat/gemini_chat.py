# core/llms/gemini_chat.py

import logging
from typing import Optional, Dict, Any
from config import model_registry as models
from core.llms.base.llm_clients import get_gemini_client

# Import types for GenerationConfig
from google.genai import types

logger = logging.getLogger(__name__)

def chat_with_gemini(
    prompt: str,
    system: Optional[str] = None,
    model: str = models.GEMINI_MODEL,
    temperature: float = 0.2,
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    """Chat with Google Gemini models, returning raw response with token information"""
    try:
        client = get_gemini_client()
        
        # Combine system and user messages for Gemini
        if system:
            combined_prompt = f"{system}\n\n{prompt}"
        else:
            combined_prompt = prompt
        
        # Generate content using the correct API structure
        response = client.models.generate_content(
            model=model,
            contents=combined_prompt,
            config=types.GenerateContentConfig(
                temperature=temperature,
                top_p=1.0,
                top_k=1,
                max_output_tokens=4000
            )
        )
        
        # Extract content
        content = (response.text or "").strip()
        
        # Gemini doesn't provide token usage in free tier
        # Return 0 for both prompt and completion tokens
        tokens_prompt = 0
        tokens_completion = 0
        
        # Return structured response
        return {
            "content": content,
            "model": model,
            "tokens_prompt": tokens_prompt,
            "tokens_completion": tokens_completion,
            "tokens_used": tokens_prompt + tokens_completion,
            "provider": "gemini"
        }
        
    except Exception as e:
        logger.error(f"Gemini API call failed: {e}")
        raise 