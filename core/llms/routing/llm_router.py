import logging
from typing import Optional, Dict, Any
from core.llms.base.provider_factory import LLMProviderFactory
from core.llms.utils.response_processor import LLMResponseProcessor
from core.llms.utils.config_manager import LLMConfigManager
from core.tools.logging.core.manager import get_logger
from core.tools.logging.core.decorators import log_span

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# 📡 Backend Routing Logic
# ─────────────────────────────────────────────────────────────

def route_with_profile(
    prompt: str,
    system: Optional[str],
    profile: Dict[str, Any],
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Routes prompt using profile into correct LLM backend. Returns structured response.
    """
    provider = profile.get("provider")
    model = profile.get("model")
    temperature = profile.get("temperature", 0.2)

    if not provider or not model:
        raise ValueError("Profile missing provider or model.")

    raw = LLMProviderFactory.dispatch_to_backend(provider, prompt, system, model, temperature, agent_name)
    
    return LLMResponseProcessor.process_chat_response(raw, model, provider, agent_name)

def route_embedding_with_profile(
    text: str,
    profile: Dict[str, Any],
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Routes embedding request using profile into correct backend. Returns structured response.
    """
    provider = profile.get("provider")
    model = profile.get("model")

    if not provider or not model:
        raise ValueError("Profile missing provider or model.")

    raw = LLMProviderFactory.dispatch_embedding_to_backend(provider, text, model, agent_name)
    
    return LLMResponseProcessor.process_embedding_response(raw, model, provider, agent_name)

# Note: Provider dispatch and response processing moved to dedicated components
# - LLMProviderFactory handles provider routing
# - LLMResponseProcessor handles response normalization
# - LLMConfigManager handles configuration management

# ─────────────────────────────────────────────────────────────
# 🧠 LLM Router Class
# ─────────────────────────────────────────────────────────────

class LLMRouter:
    def __init__(self, profiles: Optional[Dict[str, Dict[str, Any]]] = None):
        self.profiles = profiles or {}
        self.logger = get_logger()

    @log_span("llm_router_call", "llm_router")
    def call(self, agent_name: str, prompt: str, context: Optional[str] = None, overrides: Optional[dict] = None) -> Dict[str, Any]:
        # Centralized profile lookup with overrides
        profile = LLMConfigManager.get_profile(agent_name, overrides)
        
        try:
            result = route_with_profile(prompt, context, profile, agent_name)
            # ❌ no emits here - telemetry handled by Switchboard
            return result
        except Exception:
            # ❌ no emits here - telemetry handled by Switchboard
            raise
    
    @log_span("embedding_router_call", "embedding_router")
    def embed(self, agent_name: str, text: str, overrides: Optional[dict] = None) -> Dict[str, Any]:
        """Embed text using the same routing logic as chat"""
        # Use embedding profile or fallback to chat profile
        profile = LLMConfigManager.get_profile(agent_name, overrides)
        
        # For embeddings, we might want different defaults
        embedding_profile = LLMConfigManager.get_embedding_profile(profile)
        
        return route_embedding_with_profile(text, embedding_profile, agent_name)
    
    # Note: Streaming is handled by the AutoGen v2 wrapper in
    # core/tools/core/streaming_router.py. LLMRouter focuses on non-streaming calls.

