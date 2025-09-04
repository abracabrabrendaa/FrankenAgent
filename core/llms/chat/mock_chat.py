import logging
import time
import random
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Predefined responses for different types of prompts
MOCK_RESPONSES = {
    "workflow": "I'll help you create a workflow. Here's a step-by-step plan: 1) Define goals, 2) Identify agents, 3) Set up collaboration patterns, 4) Test and iterate.",
    "agent": """agent_name: TestAgent
description: A specialized agent for testing purposes
inputs:
  - workflow_context
  - user_request
outputs:
  - agent_spec
capabilities:
  - task_analysis
  - decision_making
  - result_reporting
tools:
  - analysis_tool
  - reporting_tool""",
    "analysis": "Based on my analysis, I found several key insights: 1) The data shows clear patterns, 2) There are optimization opportunities, 3) The current approach is effective but can be improved.",
    "decision": "After careful consideration, I recommend proceeding with option A. This choice offers the best balance of efficiency, cost-effectiveness, and reliability.",
    "summary": "Here's a concise summary of the key points: The project is progressing well, with clear milestones achieved and a solid foundation for future development.",
    "default": "I understand your request and will process it accordingly. This is a mock response for testing purposes."
}

def chat_with_mock(prompt: str, system: Optional[str] = None, model: str = "test-model", temperature: float = 0.2, agent_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Mock LLM implementation for testing - returns predefined responses instantly.
    
    Args:
        prompt (str): User input (used to determine response type)
        system (str): Optional system prompt (ignored in mock)
        model (str): Model name (ignored in mock)
        temperature (float): Temperature (ignored in mock)
        agent_name (str): Agent name for logging
        
    Returns:
        dict: Mock response with content and metadata
    """
    
    try:
        # Simulate minimal processing time (1-5ms)
        time.sleep(random.uniform(0.001, 0.005))
        
        # Determine response based on prompt content
        prompt_lower = prompt.lower()
        if any(word in prompt_lower for word in ["agent specification", "yaml", "agent_name", "design an agent"]):
            response_content = MOCK_RESPONSES["agent"]
        elif any(word in prompt_lower for word in ["workflow", "create workflow", "build workflow"]):
            response_content = MOCK_RESPONSES["workflow"]
        elif any(word in prompt_lower for word in ["agent", "create agent", "build agent"]):
            response_content = MOCK_RESPONSES["agent"]
        elif any(word in prompt_lower for word in ["analyze", "analysis", "analyze data"]):
            response_content = MOCK_RESPONSES["analysis"]
        elif any(word in prompt_lower for word in ["decision", "choose", "recommend"]):
            response_content = MOCK_RESPONSES["decision"]
        elif any(word in prompt_lower for word in ["summary", "summarize", "summarise"]):
            response_content = MOCK_RESPONSES["summary"]
        else:
            response_content = MOCK_RESPONSES["default"]
        
        # Calculate mock token usage (rough approximation)
        prompt_tokens = len(prompt.split()) * 1.3  # Rough token estimation
        completion_tokens = len(response_content.split()) * 1.3
        total_tokens = int(prompt_tokens + completion_tokens)
        
        # Return structured response
        return {
            "content": response_content,
            "model": model,
            "tokens_prompt": int(prompt_tokens),
            "tokens_completion": int(completion_tokens),
            "tokens_used": total_tokens,
            "provider": "mock"
        }
        
    except Exception as e:
        logger.error(f"Mock chat failed: {e}")
        raise 