#!/usr/bin/env python3
"""
Simple test script to verify all LLM providers still work after refactoring.
Tests each provider through the LLM router to ensure the full pipeline works.
"""

from core.tools.core.llm_router import LLMRouter
from core.llms.config_manager import LLMConfigManager

def test_provider_via_router(router, name, provider_name, model):
    """Test a single LLM provider through the router with a simple prompt."""
    print(f"\n--- Testing {name} ---")
    
    try:
        # Create a test profile for this provider
        test_profile = {
            "provider": provider_name,
            "model": model,
            "temperature": 0.1
        }
        
        # Test basic chat through the router
        response = router.call(
            agent_name=f"test_{provider_name}",
            prompt="Say 'Hello, I am working!'",
            context="You are a helpful AI assistant. Keep responses very short.",
            overrides=test_profile
        )
        
        print(f"✓ Chat successful")
        print(f"  Provider: {provider_name}")
        print(f"  Model: {model}")
        print(f"  Response: {response.get('content', str(response))[:100]}...")
        
        # Check for token information and cost
        if isinstance(response, dict):
            tokens_prompt = response.get('tokens_prompt', 0)
            tokens_completion = response.get('tokens_completion', 0)
            tokens_used = response.get('tokens_used', 0)
            cost_estimate = response.get('cost_estimate', 0.0)
            
            print(f"  Tokens prompt: {tokens_prompt}")
            print(f"  Tokens completion: {tokens_completion}")
            print(f"  Tokens used: {tokens_used}")
            print(f"  Cost: ${cost_estimate:.6f}")
        else:
            print(f"  Response type: {type(response).__name__}")
        
        return True
        
    except Exception as e:
        print(f"✗ Failed: {type(e).__name__}: {e}")
        return False

def main():
    """Test all LLM providers through the router."""
    print("=" * 60)
    print("LLM Provider Router Test")
    print("=" * 60)
    
    # Initialize the LLM router
    router = LLMRouter()
    
    # Test each provider through the router
    providers_to_test = [
        ("Mock LLM", "mock", "test-model"),
        ("OpenAI", "openai", "gpt-4o-mini"),
        ("Anthropic Claude", "claude", "claude-3-haiku-20240307"),
        ("DeepSeek", "deepseek", "deepseek-chat"),
        ("Kimi/Moonshot", "kimi", "moonshot-v1-8k"),
        ("Gemini", "gemini", "gemini-1.5-flash"),
        ("Local/Ollama", "local", "llama3.2:3b")
    ]
    
    results = []
    
    for name, provider_name, model in providers_to_test:
        success = test_provider_via_router(router, name, provider_name, model)
        results.append((name, success))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    working = 0
    total = len(results)
    
    for name, success in results:
        status = "✓ WORKING" if success else "✗ FAILED"
        print(f"{name}: {status}")
        if success:
            working += 1
    
    print(f"\nResults: {working}/{total} providers working")
    if working == total:
        print("🎉 All LLM providers are working correctly through the router!")
    else:
        print("⚠️  Some providers have issues - check the errors above")

if __name__ == "__main__":
    main()
