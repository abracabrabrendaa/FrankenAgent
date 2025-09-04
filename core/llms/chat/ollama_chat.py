import logging
import requests
import json
from typing import Optional, Dict, Any
from config.config import get_config
from config.model_registry import LOCAL_MODEL

logger = logging.getLogger(__name__)

def chat_with_local(prompt: str, system: Optional[str] = None, model: str | None = None, temperature: float = 0.2, agent_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Real Ollama integration via HTTP API.
    
    Args:
        prompt (str): User input
        system (str): Optional system prompt
        model (str): Model to use (defaults to config value)
        temperature (float): Temperature for generation
        agent_name (str): Optional agent name for logging
        
    Returns:
        dict: Model response with content and metadata
    """
    # Get model name and Ollama URL at the top
    model = model or get_config().get("LOCAL_MODEL_NAME", LOCAL_MODEL)
    ollama_url = get_config().get("endpoint") or "http://localhost:11434"
    
    try:
        api_url = f"{ollama_url}/api/generate"
        
        # Prepare messages
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        # Prepare request payload
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        
        logger.info(f"Calling Ollama API: {model} at {api_url}")
        
        # Make request to Ollama
        response = requests.post(
            api_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=60  # 60 second timeout
        )
        
        if response.status_code == 200:
            result = response.json()
            content = result.get("response", "")
            
            # Ollama provides eval_count (completion tokens) but not prompt tokens
            # We'll estimate prompt tokens as roughly 70% of total
            tokens_completion = result.get("eval_count", 0)
            tokens_prompt = int(tokens_completion * 0.7) if tokens_completion > 0 else 0
            
            return {
                "content": content,
                "model": model,
                "tokens_prompt": tokens_prompt,
                "tokens_completion": tokens_completion,
                "tokens_used": tokens_prompt + tokens_completion,
                "provider": "local"
            }
        else:
            error_msg = f"Ollama API error: {response.status_code} - {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
            
    except requests.exceptions.ConnectionError:
        error_msg = f"Could not connect to Ollama at {ollama_url}. Is Ollama running?"
        logger.error(error_msg)
        raise Exception(error_msg)
    except Exception as e:
        logger.exception(f"Ollama API call failed: {e}")
        raise
