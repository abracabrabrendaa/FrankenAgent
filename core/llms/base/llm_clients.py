# core/llms/llm_clients.py

import os
from openai import OpenAI
from anthropic import Anthropic

def get_openai_client():
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def get_deepseek_client():
    return OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.com"
    )

def get_anthropic_client():
    return Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def get_kimi_client():
    return OpenAI(
        api_key=os.getenv("MOONSHOT_API_KEY"),
        base_url="https://api.moonshot.ai/v1"
    )

def get_gemini_client():
    from google import genai
    # The client gets the API key from the environment variable `GEMINI_API_KEY` automatically
    client = genai.Client()
    return client
