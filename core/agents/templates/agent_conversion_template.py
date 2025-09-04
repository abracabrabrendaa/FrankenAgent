#!/usr/bin/env python3
"""
AgentConversionTemplate - Minimal template for converting agents to corev2

## 🎯 **Our Basic Agent Framework - 5 Lines:**

1. **Agent defines core prompt template** - Just the business logic instructions, no boilerplate (ContextBuilder handles the rest)
2. **ContextBuilder automatically injects** - All workflow inputs, user text, goal, backstory get automatically mapped into the prompt
3. **Agent calls LLM** via `ctx["svc"]["inference"].call()` - Uses injected service, no direct LLM dependencies
4. **Agent returns standardized format** `{reply, artifacts, metadata}` - Consistent structure that works in both modes
5. **Ports transform output for each mode** - AutoGenPort turns `reply` into `AgentMessage.content` for chat, LangGraphPort maps `reply` to `agent_name_output` field for workflow field mapping via config
**The magic:** Agents focus purely on their domain logic while the infrastructure handles all the framework complexity.

## 🔄 **Conversion Rules:**

CONVERSION:
1. _run(inputs) → _brain(ctx)
2. inputs["field"] → ctx["input"]["field"] 
3. return {"reply": result, "artifacts": {}, "metadata": {}}
4. Use self.compose_prompt(ctx) for LLM calls
"""

from __future__ import annotations
from typing import Dict, Any
from corev2.agents.agno_base import BaseAgent


class AgentConversionTemplate(BaseAgent):
    """Minimal template - copy this class and modify for your agent."""
    
    core_prompt_template = """\
### this is the core prompt template - where the agent will be doing its work. 
this is where you will put the business logic of the agent.
The context will be provided by the context assembler.
That will include the user_text, input, goal, backstory, and other context."
"""
    
    def __init__(self, **kwargs):
        super().__init__(
            name="AgentConversionTemplate",
            role="template agent",
            goal="demonstrate corev2 pattern",
            **kwargs
        )
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning method - replace your old _run() method with this.
        
        This method receives unified context from both chat and workflow modes.
        The ContextBuilder automatically injects all inputs into your prompt.
        """
        try:
            # Get the assembled prompt with all context injected
            prompt = self.compose_prompt(ctx)
            
            # Call LLM via injected service
            response = await ctx["svc"]["inference"].call(
                agent_name=self.name, 
                content=prompt, 
                operation="chat"
            )
            
            # Return standardized format
            return {
                "reply": str(response),
                "artifacts": {"response": response},
                "metadata": {"action": "process_request", "status": "success"}
            }
            
        except Exception as e:
            # Handle errors gracefully
            return {
                "reply": f"Error: {str(e)}",
                "artifacts": {},
                "metadata": {"action": "error", "error": str(e), "status": "failed"}
            }
    
    def _additional_logic_if_needed(self, ctx: Dict[str, Any], response: Any) -> Dict[str, Any]:
        """
        Example helper method for additional processing.
        
        Use this pattern when you need to:
        - Extract metadata from responses
        - Process inputs before LLM calls
        - Transform outputs for downstream use
        - Add custom validation or logic
        
        Examples:
        - CoderAgent uses this for metadata extraction
        - QAAgent uses this for response parsing
        - Custom agents use this for domain-specific logic
        """
        return {
            "action": "additional_logic",
            "input_keys": list(ctx["input"].keys()),
            "response_type": type(response).__name__,
            "context_mode": ctx["meta"].get("mode", "unknown")
        }
