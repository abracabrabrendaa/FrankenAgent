# config/config.py

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from typing import Dict, Any, Optional
from dotenv import load_dotenv
# Constants moved here to avoid circular imports
DEFAULT_TEMPERATURE = 0.2
DEFAULT_MAX_TOKENS = 2000
DEFAULT_RETRY_LIMIT = 2
DEFAULT_LOG_LEVEL = "DEBUG"
from config.model_registry import (
    OPENAI_MODEL,
    CLAUDE_MODEL,
    DEEPSEEK_MODEL,
    KIMI_MODEL,
    GEMINI_MODEL,
    LOCAL_MODEL,
)

# 🔄 Load .env early - ensure we load from project root
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(project_root, ".env"))


def get_config(
    env: str = "dev",
    provider: Optional[str] = None,
    overrides: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    overrides = overrides or {}

    provider_raw = provider or overrides.get("provider") or os.getenv("AGNO_LLM_PROVIDER")
    provider = str(provider_raw).lower() if provider_raw else "openai"

    use_local_only = os.getenv("USE_LOCAL_ONLY", "False").lower() == "true"
    # Use unified logging system instead of init_logger
    from core.tools.logging.core.manager import get_logger
    logger = get_logger()

    # Build provider mappings dynamically from registry
    provider_model_map = {
        "openai":     {"model": OPENAI_MODEL, "api_key_env": "OPENAI_API_KEY"},
        "anthropic":  {"model": CLAUDE_MODEL, "api_key_env": "ANTHROPIC_API_KEY"},
        "deepseek":   {"model": DEEPSEEK_MODEL, "api_key_env": "DEEPSEEK_API_KEY"},
        "kimi":       {"model": KIMI_MODEL, "api_key_env": "MOONSHOT_API_KEY"},
        "gemini":     {"model": GEMINI_MODEL, "api_key_env": "GEMINI_API_KEY"},
        "ollama":     {"model": LOCAL_MODEL, "api_key_env": None},
        "mock":       {"model": "test-model", "api_key_env": None},
        "mistral":    {"model": "mistral-large-latest", "api_key_env": "MISTRAL_API_KEY"},
    }

    defaults = provider_model_map.get(provider, {"model": "unknown", "api_key_env": None})
    api_key_env = defaults.get("api_key_env")
    api_key = os.getenv(api_key_env) if api_key_env else None

    if use_local_only:
        provider = "ollama"
        model = os.getenv("LOCAL_MODEL_NAME", LOCAL_MODEL)
        endpoint = os.getenv("LOCAL_LLM_ENDPOINT", "http://localhost:11434")
    else:
        model = overrides.get("model", defaults["model"])
        endpoint = None

    config = {
        "env": env,
        "provider": provider,
        "model": model,
        "api_key": api_key,
        "temperature": overrides.get("temperature", DEFAULT_TEMPERATURE),
        "max_tokens": overrides.get("max_tokens", DEFAULT_MAX_TOKENS),
        "retry_limit": overrides.get("retry_limit", DEFAULT_RETRY_LIMIT),
        "logger": logger,
        "log_level": overrides.get("log_level", DEFAULT_LOG_LEVEL),
        "use_local": use_local_only,
        "endpoint": endpoint,
        
    }

    config.update(overrides)
    return config

def get_agent_profile(agent_name: str, overrides: Optional[dict] = None) -> dict:
    """
    Returns the agent profile for the given agent name by integrating with the global config system.
    Precedence: overrides > global config > default config type
    """
    # If overrides provided, use them (highest precedence)
    if overrides:
        return overrides
    
    # Try to get from global config system
    try:
        from core.config.global_agent_config import get_global_config
        global_config = get_global_config()
        
        # Try different agent types in order of preference
        for agent_type in ["generated", "master", "agent"]:
            config = global_config.get_agent_config(agent_name, agent_type)
            if config and config.get("provider") and config.get("model"):
                return config
        
        # Fallback to default config type if no specific agent config found
        default_config = global_config.get_config_type("default")
        if default_config and default_config.get("provider") and default_config.get("model"):
            return default_config
            
    except Exception as e:
        # Log the error but don't fail - fallback to empty dict
        from core.tools.logging.core.manager import get_logger
        logger = get_logger()
        logger.warning(f"Failed to get agent profile for '{agent_name}' from global config: {e}")
    
    # Final fallback to empty dict
    return {}

def validate_agent_profile(profile: dict, agent_name: str):
    required_keys = ("provider", "model", "temperature")
    missing = [k for k in required_keys if k not in profile]
    if missing:
        # Log and raise for visibility
        from core.tools.logging.core.manager import get_logger
        logger = get_logger()
        logger.error(f"Profile for agent '{agent_name}' missing keys: {missing}")
        raise ValueError(f"Profile for agent '{agent_name}' missing keys: {missing}")

def merge_agent_configs(global_config: Dict[str, Any], workflow_config: Dict[str, Any], node_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge agent configurations with inheritance: global → workflow → node
    
    Args:
        global_config: Global agent defaults
        workflow_config: Workflow-specific agent config
        node_config: Node-specific agent config
        
    Returns:
        Merged configuration with node config taking precedence
    """
    merged = {}
    
    # Start with global config
    if global_config:
        merged.update(global_config)
    
    # Override with workflow config
    if workflow_config:
        merged.update(workflow_config)
    
    # Override with node config (highest precedence)
    if node_config:
        merged.update(node_config)
    
    return merged
