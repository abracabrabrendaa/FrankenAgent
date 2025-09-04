#!/usr/bin/env python3
"""
LLM Provider Factory - Creates and manages LLM provider instances
"""

import importlib
import os
import pkgutil
from pathlib import Path
from typing import Dict, Any, Optional, Callable


class LLMProviderFactory:
    """Factory for creating and managing LLM provider instances"""
    
    # Cache for loaded provider functions
    _chat_providers: Dict[str, Callable] = {}
    _embedding_providers: Dict[str, Callable] = {}
    
    @classmethod
    def _discover_providers(cls) -> tuple[Dict[str, str], Dict[str, str]]:
        """Auto-discover available providers by scanning the llms directory"""
        chat_providers = {}
        embedding_providers = {}
        
        # Get the path to the llms directory
        llms_path = Path(__file__).parent
        core_path = llms_path.parent
        
        # Scan for modules in the llms directory
        for module_info in pkgutil.iter_modules([str(llms_path)]):
            module_name = module_info.name
            
            # Skip internal modules and this factory
            if module_name.startswith('_') or module_name in ['provider_factory', 'response_processor', 'config_manager']:
                continue
            
            try:
                # Try to import the module
                module = importlib.import_module(f"core.llms.{module_name}")
                
                # Look for chat functions (chat_with_*)
                for attr_name in dir(module):
                    if attr_name.startswith('chat_with_'):
                        provider_name = attr_name.replace('chat_with_', '')
                        chat_providers[provider_name] = f"core.llms.{module_name}.{attr_name}"
                
                # Look for embedding functions (embed_with_*)
                for attr_name in dir(module):
                    if attr_name.startswith('embed_with_'):
                        provider_name = attr_name.replace('embed_with_', '')
                        embedding_providers[provider_name] = f"core.llms.{module_name}.{attr_name}"
                        
            except ImportError:
                # Skip modules that can't be imported
                continue
        
        return chat_providers, embedding_providers
    
    @classmethod
    def _load_provider(cls, provider_name: str, provider_type: str = "chat") -> Optional[Callable]:
        """Dynamically load a provider function"""
        # Discover providers if we haven't already
        if not hasattr(cls, '_chat_provider_paths'):
            cls._chat_provider_paths, cls._embedding_provider_paths = cls._discover_providers()
        
        if provider_type == "chat":
            provider_path = cls._chat_provider_paths.get(provider_name)
        else:
            provider_path = cls._embedding_provider_paths.get(provider_name)
        
        if not provider_path:
            return None
        
        try:
            # Parse the path (e.g., "core.llms.openai_chat.chat_with_openai")
            module_path, function_name = provider_path.rsplit('.', 1)
            module = importlib.import_module(module_path)
            return getattr(module, function_name)
        except (ImportError, AttributeError) as e:
            # Log the error but don't fail - provider just won't be available
            print(f"Warning: Could not load {provider_type} provider '{provider_name}': {e}")
            return None
    
    @classmethod
    def get_chat_provider(cls, name: str) -> Optional[Callable]:
        """Get a chat provider by name, loading it if necessary"""
        if name not in cls._chat_providers:
            provider_func = cls._load_provider(name, "chat")
            if provider_func:
                cls._chat_providers[name] = provider_func
        return cls._chat_providers.get(name)
    
    @classmethod
    def get_embedding_provider(cls, name: str) -> Optional[Callable]:
        """Get an embedding provider by name, loading it if necessary"""
        if name not in cls._embedding_providers:
            provider_func = cls._load_provider(name, "embedding")
            if provider_func:
                cls._embedding_providers[name] = provider_func
        return cls._embedding_providers.get(name)
    
    @classmethod
    def register_chat_provider(cls, name: str, provider_func: Callable) -> None:
        """Register a new chat provider (for custom providers)"""
        cls._chat_providers[name] = provider_func
    
    @classmethod
    def register_embedding_provider(cls, name: str, provider_func: Callable) -> None:
        """Register a new embedding provider (for custom providers)"""
        cls._embedding_providers[name] = provider_func
    
    @classmethod
    def list_chat_providers(cls) -> list[str]:
        """List all available chat providers"""
        if not hasattr(cls, '_chat_provider_paths'):
            cls._chat_provider_paths, cls._embedding_provider_paths = cls._discover_providers()
        return list(cls._chat_provider_paths.keys())
    
    @classmethod
    def list_embedding_providers(cls) -> list[str]:
        """List all available embedding providers"""
        if not hasattr(cls, '_embedding_provider_paths'):
            cls._chat_provider_paths, cls._embedding_provider_paths = cls._discover_providers()
        return list(cls._embedding_provider_paths.keys())
    
    @classmethod
    def get_available_chat_providers(cls) -> list[str]:
        """List chat providers that can actually be loaded"""
        available = []
        for provider in cls.list_chat_providers():
            if cls.get_chat_provider(provider):
                available.append(provider)
        return available
    
    @classmethod
    def get_available_embedding_providers(cls) -> list[str]:
        """List embedding providers that can actually be loaded"""
        available = []
        for provider in cls.list_embedding_providers():
            if cls.get_embedding_provider(provider):
                available.append(provider)
        return available
    
    @staticmethod
    def dispatch_to_backend(provider: str, prompt: str, system: Optional[str], model: str, temperature: float, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Route chat request to correct LLM backend"""
        provider_func = LLMProviderFactory.get_chat_provider(provider)
        if not provider_func:
            raise ValueError(f"Unrecognized or unavailable chat provider: {provider}")
        
        result = provider_func(prompt, system, model=model, temperature=temperature, agent_name=agent_name)
        
        # Handle local/ollama special case for response format
        if provider in ["local", "ollama"] and not isinstance(result, dict):
            return {"content": str(result)}
        
        return result

    @staticmethod
    def dispatch_embedding_to_backend(provider: str, text: str, model: str, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Route embedding request to correct backend"""
        provider_func = LLMProviderFactory.get_embedding_provider(provider)
        if not provider_func:
            raise ValueError(f"Unrecognized or unavailable embedding provider: {provider}")
        
        return provider_func(text, model=model, agent_name=agent_name)
