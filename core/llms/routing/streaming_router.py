#!/usr/bin/env python3
"""
Streaming Router - Handles streaming LLM operations with telemetry
"""

import logging
from typing import AsyncGenerator, Optional, Any
from core.llms.utils.response_processor import LLMResponseProcessor
from core.tools.logging.core.manager import get_logger
from config.config import get_agent_profile
from core.frameworks.autogen.base.messages import ModelClientStreamingChunkEvent

logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------------
# Thin, AssistantAgent-free streaming util
# ----------------------------------------------------------------------------
def _create_model_client_from_profile(provider: str, model: str):
    """Create a model client directly without AssistantAgent."""
    try:
        if provider == "openai":
            from autogen_ext.models.openai import OpenAIChatCompletionClient
            return OpenAIChatCompletionClient(
                model=model,
                stream_options={"include_usage": True}
            )
        elif provider == "deepseek":
            from autogen_ext.models.openai import OpenAIChatCompletionClient
            import os
            return OpenAIChatCompletionClient(  # type: ignore[arg-type]    
                model="deepseek-chat",
                base_url="https://api.deepseek.com",
                api_key=os.getenv("DEEPSEEK_API_KEY") or "",
                stream_options={"include_usage": True},
                model_info={
                    "vision": True,
                    "function_calling": True,
                    "json_output": True,
                    "structured_output": True,
                    "family": "deepseek",
                    "multiple_system_messages": False,
                },
            )
        elif provider == "kimi":
            from autogen_ext.models.openai import OpenAIChatCompletionClient
            import os
            return OpenAIChatCompletionClient(
                model="moonshot-v1-8k",
                base_url="https://api.moonshot.ai/v1",
                api_key=os.getenv("MOONSHOT_API_KEY") or "",
                stream_options={"include_usage": True},
                model_info={
                    "vision": True,
                    "function_calling": True,
                    "json_output": True,
                    "structured_output": True,
                    "family": "moonshot",
                    "multiple_system_messages": False,
                },
            )
        elif provider == "claude":
            from autogen_ext.models.anthropic import AnthropicChatCompletionClient
            return AnthropicChatCompletionClient(model=model)

        else:
            from autogen_ext.models.openai import OpenAIChatCompletionClient
            return OpenAIChatCompletionClient(
                model=model,
                stream_options={"include_usage": True}
            )
    except ImportError:
        return None


async def stream_model_events(
    *, agent_name: str, task: str, overrides: Optional[dict] = None
) -> AsyncGenerator[Any, None]:
    """Stream chunks directly from model client; no AssistantAgent involved."""
    
    from autogen_core.models import UserMessage

    profile = get_agent_profile(agent_name, overrides)
    provider = profile.get("provider", "openai")
    model = profile.get("model", "gpt-4o")

    client = _create_model_client_from_profile(provider, model)
    if client is None:
        raise RuntimeError("Model client not available for streaming")

    # Build minimal message list
    messages = [UserMessage(content=task, source="user")]

    # Initialize usage tracking
    tp = 0
    tc = 0
    cost = 0.0
    provider_name = provider

    def _harvest_usage(usage):
        if usage is None:
            return (0, 0)
        # dict-like
        if hasattr(usage, "get"):
            return (
                int(usage.get("prompt_tokens") or 0),
                int(usage.get("completion_tokens") or 0),
            )
        # attribute-style (Autogen RequestUsage dataclass)
        pt = getattr(usage, "prompt_tokens", 0) or 0
        ct = getattr(usage, "completion_tokens", 0) or 0
        return (int(pt), int(ct))

    try:
        # Prefer create_stream; if unavailable, raise
        if not hasattr(client, "create_stream"):
            raise RuntimeError("Model client does not support streaming")

        # Stream and emit consistent ModelClientStreamingChunkEvent objects
        async for ev in client.create_stream(messages):
            # 1) harvest usage FIRST (works for CreateResult/terminal objects too)
            u = getattr(ev, "usage", None)
            u_pt, u_ct = _harvest_usage(u)
            tp += u_pt
            tc += u_ct

            # 2) then map to text chunk if present and forward
            text = (
                ev if isinstance(ev, str)
                else getattr(ev, "content", None)
            )
            if text:
                yield ModelClientStreamingChunkEvent(source=agent_name, content=text)
        
        # 3) Calculate actual cost using accumulated tokens
        # Use response processor for consistent cost calculation
        raw_response = {
            "tokens_prompt": tp,
            "tokens_completion": tc,
            "content": "__USAGE_ENVELOPE__",
            "model": model
        }
        processed_response = LLMResponseProcessor.process_chat_response(
            raw_response, model, provider, agent_name
        )
        cost = processed_response.get("cost_estimate", 0.0)
        
        # 4) end-of-stream: emit envelope with the harvested numbers and calculated cost
        metadata = {
            "prompt_tokens": str(tp),
            "completion_tokens": str(tc),
            "cost_estimate": str(cost),
            "model": model,
            "provider": provider_name,
        }
        yield ModelClientStreamingChunkEvent(
            content="__USAGE_ENVELOPE__",
            source=agent_name,
            metadata=metadata,
        )
        # right after yield ModelClientStreamingChunkEvent(...)
        get_logger().emit("debug", message="emitted envelope", category="telemetry", meta_keys=list(metadata.keys()))
            
    except Exception:
        # Let caller decide fallback
        raise


async def stream_model_events_with_telemetry(
    *, agent_name: str, task: str, overrides: Optional[dict] = None, session_id: Optional[str] = None
) -> AsyncGenerator[Any, None]:
    """Stream chunks with telemetry collection - the main entry point for streaming."""
    from core.tools.logging.core.manager import get_logger
    from core.tools.telemetry.stream_tap import telemetry_tap
    
    profile = get_agent_profile(agent_name, overrides)
    logger = get_logger()
    
    # Get the raw stream
    raw_gen = stream_model_events(agent_name=agent_name, task=task, overrides=overrides)
    
    # Wrap with telemetry tap
    # Removed debug print statement
    gen_with_telemetry = telemetry_tap(
        raw_gen,
        agent_name=agent_name,
        model=profile.get("model"),
        provider=profile.get("provider"),
        session_id=session_id,  # NEW: Pass session_id
        emit=logger.emit,
    )
    
    # Return the telemetry-wrapped stream
    async for ev in gen_with_telemetry:
        yield ev