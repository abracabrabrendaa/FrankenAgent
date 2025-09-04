# core/llms/costs.py

from typing import Optional


# --- Pricing tables (can later be moved to a config file or updated via API)
PRICING_TABLE = {
    "openai": {
        "gpt-4":     (0.002, 0.008),      # input, output per 1K tokens
        "gpt-4o":    (0.005, 0.015),
        "gpt-4o-mini": (0.00015, 0.0006), # Added gpt-4o-mini pricing
        "gpt-3.5":   (0.001, 0.002),
        "gpt-4.1":   (0.003, 0.012),
        # GPT-5 models (August 2025 pricing)
        "gpt-5":     (0.00125, 0.01),     # $1.25/1M input, $10.00/1M output
        "gpt-5-mini": (0.00025, 0.002),   # $0.25/1M input, $2.00/1M output
        "gpt-5-nano": (0.00005, 0.0004),  # $0.05/1M input, $0.40/1M output
    },
    "anthropic": {
        "claude-3-7-sonnet-20250219": (0.003, 0.015),
        "claude-3-haiku-20240307": (0.00025, 0.00125),  # Added Haiku pricing
        "claude-3-5-sonnet-20241022": (0.003, 0.015),
    },
    "deepseek": {
        "deepseek-chat": (0.0007, 0.0014),  # Fixed: much more reasonable pricing
    },
    "kimi": {
        "kimi-k2-0711-preview": (0.0006, 0.0025),  # From documentation: $0.60/1M input, $2.50/1M output
        "Kimi-K2-Instruct": (0.001, 0.003),         # Updated: Together.ai pricing $1.00/1M input, $3.00/1M output
        "moonshot-v1-32k": (0.001, 0.003),         # From documentation: $1.00/1K input, $3.00/1K output
        "moonshot-v1-128k": (0.002, 0.006),        # From documentation: $2.00/1K input, $6.00/1K output
    },
    "gemini": {
        "gemini-1.5-pro": (0.00375, 0.0105),      # input, output per 1K tokens
        "gemini-1.5-flash": (0.000075, 0.0003),   # Much cheaper, faster
        "gemini-1.5-pro-vision": (0.00375, 0.0105), # Same as pro for now
    }
}


def estimate_cost(provider: str, model: str, prompt_tokens: int, completion_tokens: int) -> Optional[float]:
    """
    Estimate cost based on provider, model, and token usage.
    Returns None if pricing is not found.
    """
    provider_pricing = PRICING_TABLE.get(provider.lower())
    if not provider_pricing:
        return None

    # Try exact model match first
    model_pricing = provider_pricing.get(model)
    if not model_pricing:
        # Try partial model key fallback (e.g., gpt-4o → gpt-4)
        for key, pricing in provider_pricing.items():
            if key in model:
                model_pricing = pricing
                break

    if not model_pricing:
        return None

    prompt_rate, completion_rate = model_pricing
    return round(
        (prompt_tokens / 1000) * prompt_rate +
        (completion_tokens / 1000) * completion_rate, 6
    )
