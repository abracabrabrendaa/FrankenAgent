#!/usr/bin/env python3
"""
Test script for context injection sink
"""

import os
import sys

# Add the core directory to the path
sys.path.insert(0, 'core')

def test_context_injection():
    """Test the context injection sink"""
    
    # Set the environment variable to enable context injection debugging
    os.environ["CONTEXT_INJECTION_DEBUG"] = "true"
    
    # Initialize logging
    from core.tools.logging.core.manager import get_logger
    logger = get_logger()
    
    # Emit a test prompt_context event
    logger.emit("debug", 
               message="Test prompt context",
               category="prompt_context",
               agent_name="test_agent",
               prompt="This is a test prompt with some content\nAnd multiple lines\nTo test formatting",
               model="gpt-4",
               provider="openai",
               mode="workflow",
               session_id="test_session_123",
               turn_number=1,
               template_length=50,
               final_length=200,
               context_keys=["input", "user_text", "meta"],
               meta_keys=["goal", "role", "mode"])
    
    print("✅ Context injection test completed!")
    print("Check the output above for formatted context injection debug information.")

if __name__ == "__main__":
    test_context_injection()
