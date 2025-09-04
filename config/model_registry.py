# config/model_registry.py

# Anthropic Claude models
ANTHROPIC_MODELS = {
    "haiku": "claude-3-haiku-20240307",
    "sonnet": "claude-3-sonnet-20240229",
    "sonnet37": "claude-3-7-sonnet-20250219",
    "opus": "claude-3-opus-20240229",
}

# DeepSeek hosted models
DEEPSEEK_MODELS = {
    "deepseek": "deepseek-chat",
    "starcoder2": "codellama/CodeLlama-34b-Instruct-hf",
}

# OpenAI models
OPENAI_MODELS = {
    "gpt4": "gpt-4",
    "gpt4o": "gpt-4o",
    "gpt3.5": "gpt-3.5-turbo-0125",
    "gpt4.1": "gpt-4.1",
}

# Kimi models (Moonshot API)
KIMI_MODELS = {
    "k2": "kimi-k2-0711-preview",
    "k2-32k": "moonshot-v1-32k", 
    "k2-128k": "moonshot-v1-128k",
}

# Gemini models
GEMINI_MODELS = {
    "gemini_pro": "gemini-1.5-pro",
    "gemini_flash": "gemini-1.5-flash",
    "gemini_pro_vision": "gemini-1.5-pro-vision",
}

# Local models
LOCAL_MODELS = {
    "gemma": "gemma:2b",
    "phi3": "phi3:latest",
    "tinyllama": "tinyllama:latest",
}

# Top-level aliases
OPENAI_MODEL = OPENAI_MODELS["gpt4o"]
CLAUDE_MODEL = ANTHROPIC_MODELS["haiku"]
DEEPSEEK_MODEL = DEEPSEEK_MODELS["deepseek"]
KIMI_MODEL = KIMI_MODELS["k2"]
GEMINI_MODEL = GEMINI_MODELS["gemini_flash"]
LOCAL_MODEL = LOCAL_MODELS["gemma"]

def resolve_model_name(name: str) -> str:
    """Resolve model name from any registry"""
    for registry in [ANTHROPIC_MODELS, DEEPSEEK_MODELS, OPENAI_MODELS, KIMI_MODELS, GEMINI_MODELS, LOCAL_MODELS]:
        if name in registry:
            return registry[name]
    return name
