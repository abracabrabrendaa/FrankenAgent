#!/usr/bin/env python3
"""
SkeletonAgent - Template for new corev2 agents

## 🎯 **Our Basic Agent Framework - 5 Lines:**

1. **Agent defines core prompt template** - Just the business logic instructions, no boilerplate (ContextBuilder handles the rest)
2. **ContextBuilder automatically injects** - All workflow inputs, user text, goal, backstory get automatically mapped into the prompt
3. **Agent calls LLM** via `ctx["svc"]["inference"].call()` - Uses injected service, no direct LLM dependencies
4. **Agent returns standardized format** `{reply, artifacts, metadata}` - Consistent structure that works in both modes
5. **Ports transform output for each mode** - AutoGenPort turns `reply` into `AgentMessage.content` for chat, LangGraphPort maps `reply` to `agent_name_output` field for workflow field mapping via config

**The magic:** Agents focus purely on their domain logic while the infrastructure handles all the framework complexity.

This template demonstrates the corev2 dual-mode pattern.
"""

from __future__ import annotations
from typing import Dict, Any
from corev2.agents.agno_base import BaseAgent


class SkeletonAgent(BaseAgent):
    """
    Template agent demonstrating the corev2 dual-mode architecture.
    
    This agent can be used in BOTH:
    1. **Chat Mode** - Interactive conversations via AutoGen
    2. **Workflow Mode** - Deterministic DAGs via LangGraph
    
    """
    
    # ── CORE PROMPT TEMPLATE ─────────────────────────────────────────────
    core_prompt_template = """\
.
"""
    
    def __init__(self, **kwargs):
        """
        Initialize agent with identity and contract only.
        """
        super().__init__(
            name="SkeletonAgent",
            role="template agent",
            goal="demonstrate corev2 agent patterns",
            **kwargs
        )
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning method - identical for both chat and workflow modes.
        
        Returns standardized dict with keys: reply, artifacts, metadata
        """
        
        # 1️⃣ CORE PROMPT
        prompt = self.compose_prompt(ctx)
        
        # 2️⃣ INFERENCE
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )

        # 3️⃣ OUTPUT
        return {
            "reply": str(response),
            "artifacts": {},
            "metadata": {"action": "process_request"}
        }


# ── EXTENDED PATTERNS ───────────────────────────────────────────────────

class ExampleWithCustomProcessing(SkeletonAgent):
    """
    Example showing custom input processing when needed.
    """
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        # Custom input processing (only if needed)
        processed_inputs = self._custom_process_inputs(ctx)
        
        # Use processed inputs in prompt
        prompt = self.compose_prompt(ctx)
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        
        return {
            "reply": str(response),
            "artifacts": {"processed_inputs": processed_inputs},
            "metadata": {"action": "custom_processing"}
        }
    
    def _custom_process_inputs(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Custom input processing - only implement if needed."""
        # Example: Transform workflow inputs into a specific format
        return ctx["input"]


class ExampleWithMetadataExtraction(SkeletonAgent):
    """
    Example showing metadata extraction for complex outputs.
    """
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self.compose_prompt(ctx)
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        
        # Extract metadata for downstream processing
        metadata = self._extract_metadata(ctx, response)
        
        return {
            "reply": str(response),
            "artifacts": {"raw_response": response},
            "metadata": metadata
        }
    
    def _extract_metadata(self, ctx: Dict[str, Any], response: Any) -> Dict[str, Any]:
        """Extract metadata for downstream processing."""
        return {
            "action": "metadata_extraction",
            "input_keys": list(ctx["input"].keys()),
            "response_type": type(response).__name__
        }


class ExampleWithErrorHandling(SkeletonAgent):
    """
    Example showing robust error handling.
    
    The base pattern handles basic errors, but you can add custom
    error handling for specific failure modes.
    """
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        try:
            prompt = self.compose_prompt(ctx)
            response = await ctx["svc"]["inference"].call(
                agent_name=self.name, 
                content=prompt, 
                operation="chat"
            )
            
            return {
                "reply": str(response),
                "artifacts": {},
                "metadata": {"action": "process_request"}
            }
            
        except Exception as e:
            # Custom error handling
            return {
                "reply": f"Processing failed: {str(e)}",
                "artifacts": {},
                "metadata": {
                    "action": "error",
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            }


# ── HOW DUAL-MODE WORKS ─────────────────────────────────────────────────
"""
The corev2 architecture enables dual-mode operation through the unified _brain() method.
The 5-point framework above explains the key mechanisms.
"""
