#!/usr/bin/env python3
"""
Embedding Backends - Follows the same pattern as chat backends
Provides embedding functions for different providers.
"""

import logging
from typing import Dict, Any, Optional
from core.llms.base.llm_clients import get_openai_client

logger = logging.getLogger(__name__)

def embed_with_openai(text: str, model: str = "text-embedding-ada-002", agent_name: Optional[str] = None) -> Dict[str, Any]:
    """Embed text using OpenAI embeddings"""
    try:
        client = get_openai_client()
        response = client.embeddings.create(
            model=model,
            input=text
        )
        
        embedding = response.data[0].embedding
        usage = response.usage
        
        return {
            "embedding": embedding,
            "model": model,
            "tokens_used": usage.total_tokens if usage else 0,
            "cost_estimate": 0.0,  # OpenAI embeddings are very cheap
            "provider": "openai"
        }
    except Exception as e:
        logger.error(f"OpenAI embedding failed: {e}")
        raise

def embed_with_local(text: str, model: str = "BAAI/bge-small-en-v1.5", agent_name: Optional[str] = None) -> Dict[str, Any]:
    """Embed text using local BGE model"""
    try:
        # Lazy import to avoid dependency issues
        from FlagEmbedding import FlagModel
        
        # Initialize model (this will be cached)
        embedder = FlagModel(model, use_fp16=True)
        
        # Get embedding
        embedding = embedder.encode(text).tolist()
        
        return {
            "embedding": embedding,
            "model": model,
            "tokens_used": len(text.split()),  # Rough approximation
            "cost_estimate": 0.0,  # Local models are free
            "provider": "local"
        }
    except Exception as e:
        logger.error(f"Local embedding failed: {e}")
        raise

def embed_with_bge(text: str, model: str = "BAAI/bge-small-en-v1.5", agent_name: Optional[str] = None) -> Dict[str, Any]:
    """Embed text using BGE model (alias for local)"""
    return embed_with_local(text, model, agent_name) 