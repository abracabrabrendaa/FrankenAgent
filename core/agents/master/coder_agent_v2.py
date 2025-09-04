#!/usr/bin/env python3
"""
CoderAgent_v2 - Unified agent for code generation and refinement
"""

from typing import Dict, Any

from core.agents.core.infra.agno_base import BaseAgent


class CoderAgent_v2(BaseAgent):
    """
    Dual-mode coder agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """
    
    core_prompt_template = """\
You are a senior Python engineer.

If this is a code generation request, build the agent according to these specifications:

## SPEC (if any)
{agent_spec}

### Hard Requirements
1. The class must inherit from core.agents.core.infra.agno_base import BaseAgent.
2. Implement an `async _brain(self, ctx: Dict[str, Any])` entry-point.
3. Use `ctx["svc"]["inference"].call()` for any LLM interaction (with `await`).
4. Return a `Dict[str, Any]` with keys: reply, artifacts, metadata.
5. the business logic should be in the _brain method. Do not use placeholders - this must be a fully functional agent.

### Available Template
Use this as a starting point but make it a fully functional agent
{AGENT_SKELETON}

If this is a refinement request, understand the request and make the appropriate refinements to the existing code.

Output ONLY valid Python in a single code block.
"""

    def __init__(self, **kwargs):
        super().__init__(
            name="CoderAgent_v2",
            role="coder", 
            goal="generates agents according to specifications",
            **kwargs
        )

    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning – identical for both modes.
        ---------------------------------------------------
        ctx structure (prepared by ContextAssembler):
            ctx["user_text"]         – user's raw request (standardized)
            ctx["input"]             – raw inputs dict or {"content": "..."}
            ctx["meta"]["mode"]      ∈ {"workflow", "chat"}
            ctx["meta"]["agent_spec"] – workflow spec (if any)
            ctx["state"]             – agent's persistent state
        """
        
        # 🧩 AGENT_SKELETON template for new agents + ports
        AGENT_SKELETON = '''
# {agent_name}.py
from typing import Dict, Any
from corev2.agents.agno_base import BaseAgent

class {agent_cls}(BaseAgent):
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        user_text = ctx["user_text"]  # Standardized user text field
        return {{
            "reply": f"Processed: {{user_text}}",
            "artifacts": {{}},
            "metadata": {{}}
        }}
'''
    
        # The template will be populated with context by PromptService
        prompt = self.compose_prompt(ctx)
        
        # Let services handle the LLM call
        code = str(await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        ))
        # Strip markdown code block syntax like the master coder agent
        code = code.strip().removeprefix("```python").removesuffix("```").strip()
        
        # Extract metadata for agent registration
        metadata = self._extract_coder_metadata(ctx)
        
        return {
            "reply": code,
            "artifacts": {"draft_code": code},
            "metadata": metadata
        }

    def _extract_coder_metadata(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata specifically for agent registration"""
        
        # Get agent_spec from context
        spec = ctx["input"].get("agent_spec") or ctx["meta"].get("agent_spec")
        
        # Extract agent_name like the master coder agent does
        agent_name = "unnamed_agent"
        if spec and isinstance(spec, str):
            lines = spec.splitlines()
            agent_name_raw = next((l.split(":")[1].strip() for l in lines if "agent_name" in l.lower()), "unnamed_agent")
            agent_name = agent_name_raw.strip().lower().replace(" ", "_")
        
        # Get goal from context
        goal = ctx["input"].get("goal") or ctx["meta"].get("goal", "")
        
        return {
            "agent_name": agent_name,
            "goal": goal,
            "tools": [],
            "action": "initial_generation"
        } 