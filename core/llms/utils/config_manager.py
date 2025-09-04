#!/usr/bin/env python3
"""
LLM Configuration Manager - Manages agent profiles and configuration
"""

from typing import Dict, Any, Optional
from config.config import get_agent_profile


class LLMConfigManager:
    """Manages LLM configuration and agent profiles"""
    
    @staticmethod
    def get_profile(agent_name: str, overrides: Optional[dict] = None) -> Dict[str, Any]:
        """Get agent profile with optional overrides"""
        return get_agent_profile(agent_name, overrides)
    
    @staticmethod
    def validate_profile(profile: Dict[str, Any], agent_name: str) -> None:
        """Validate that profile has required keys"""
        required_keys = ("provider", "model")
        missing = [k for k in required_keys if k not in profile]
        if missing:
            raise ValueError(f"Profile for agent '{agent_name}' missing keys: {missing}")
    
    @staticmethod
    def get_embedding_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
        """Get embedding-specific profile with defaults"""
        return {
            **profile,
            "model": profile.get("embedding_model", "text-embedding-ada-002"),  # Default embedding model
            "provider": profile.get("embedding_provider", "openai")  # Default embedding provider
        }
    
    @staticmethod
    def infer_provider(model: str) -> str:
        """Infer provider from model name using discovered providers"""
        # Import here to avoid circular imports
        from core.llms.base.provider_factory import LLMProviderFactory
        
        # Get all available chat providers
        available_providers = LLMProviderFactory.get_available_chat_providers()
        
        # Try to match model name patterns to available providers
        model_lower = model.lower()
        
        # Check each available provider for model name patterns
        for provider in available_providers:
            if provider in model_lower:
                return provider
        
        # If no direct match, try common model name patterns
        if any(x in model_lower for x in ["gpt", "ada", "dall"]):
            if "openai" in available_providers:
                return "openai"
        elif "claude" in model_lower:
            if "claude" in available_providers:
                return "claude"
        elif "deepseek" in model_lower:
            if "deepseek" in available_providers:
                return "deepseek"
        elif any(x in model_lower for x in ["phi", "gemma", "llama", "starcoder"]):
            if "local" in available_providers:
                return "local"
            elif "ollama" in available_providers:
                return "ollama"
        
        # Default to first available provider, or "openai" if none available
        return available_providers[0] if available_providers else "openai"
