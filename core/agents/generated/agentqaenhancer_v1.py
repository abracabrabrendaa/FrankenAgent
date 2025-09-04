# ──────────────────────────────────────────────────────────
# 🧠 Auto-generated Agent
# Name: agentqaenhancer
# Version: v2.0
# Created: 2025-07-05 21:50:00 UTC
# Goal: Review an existing agent implementation and generate structured QA recommendations for HITL-based upgrades.
# DO NOT MODIFY THIS FILE MANUALLY — it may be overwritten
# ──────────────────────────────────────────────────────────

from core.agents.core.infra.agno_base import BaseAgent
from typing import Dict, Any
from core.tools.node_types.agent_nodes.qa_logic import parse_qa_response, generate_qa_prompt
import os

class AgentQAEnhancer(BaseAgent):
    def __init__(self, **kwargs):
        super().__init__(
            name="AgentQAEnhancer",
            role="Post-production QA agent",
            goal="Review agent code and provide structured QA recommendations for refinement.",
            **kwargs
        )

    async def _run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        try:
            agent_code_path = inputs["agent_code.py"]
            agent_spec = inputs.get("agent_spec", "No spec provided.")
            workflow_context = inputs.get("workflow_context", "")
            user_request = inputs.get("user_request", "")

            # Read the original code
            with open(agent_code_path, 'r') as f:
                code = f.read()

            # Generate structured QA prompt
            prompt = generate_qa_prompt(spec=agent_spec, code=code, goal=workflow_context)
            prompt += f"\n\nUSER REQUEST:\n{user_request}\n"
            prompt += "\n\nIMPORTANT: If you do not know, or cannot determine correctness, respond with: VERDICT: FAIL"

            # Call LLM
            response = await self._call_llm(prompt)
            if isinstance(response, dict):
                output_text = response.get("content", response)
            else:
                output_text = response

            # Parse response using shared logic
            qa_result = parse_qa_response(output_text)
            return qa_result

        except Exception as e:
            return {
                "error": str(e),
                "traceback": self._format_traceback()
            }

    def _format_traceback(self) -> str:
        import traceback
        return traceback.format_exc()
