from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent
from core.frameworks.langgraph.node_types.agent_nodes.qa_logic import parse_qa_response

class QAAgent_v2(BaseAgent):
    """QA Agent (corev2) supporting both workflow and chat modes."""
    
    core_prompt_template = """\
evaluate the agent spec and code for correctness and quality against the original goal
Respond **only** with exactly:
VERDICT: <PASS or FAIL>
REASON: <detailed explanation>
ISSUES: <comma-separated list>
SUGGESTIONS: <comma-separated list>
If you can't determine correctness, use VERDICT: FAIL."""

    def __init__(
        self,
        goal: str = "Critically evaluate the agent implementation for correctness and quality.",
        **kwargs
    ):
        # ── 1️⃣ Call BaseAgent constructor ───────────────────────────────
        #    This wires up LLMRouter, memory, logging, tools, etc.
        super().__init__(
            name="QAAgent_v2",
            role="qa",
            goal=goal,
            **kwargs
        )

    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Single‐brain for both LangGraph (workflow) and AutoGen (chat).
        PROOF: Input field is completely generic - field mapping handles everything!
        ctx contains:
          - ctx['meta']['mode'] ∈ {'workflow','chat'}
          - ctx['input'] and ctx['meta']['history']
          - ctx['user_text'], 
          - ctx['state'], etc.
        """

        # ✅ Use compose_prompt for single source of truth
        prompt = self.compose_prompt(ctx)
        
        # ── 4️⃣ Invoke the LLM (async call via services) ──────────────────────
        llm_response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        # ── 5️⃣ Parse LLM output & wrap into our contract ──────────────────
        qa = parse_qa_response(llm_response)
        verdict = qa.get("verdict", "FAIL")

        return {
            "reply": (
                "QA Evaluation Complete\n\n"
                f"VERDICT: {verdict}\n"
                f"REASON: {qa.get('reason', '')}\n"
                f"ISSUES: {qa.get('issues', [])}\n"
                f"SUGGESTIONS: {qa.get('suggestions', [])}"
            ),
            "metadata": {
                "qa_verdict": verdict,
                "qa_reason": qa.get("reason"),
                "qa_issues": qa.get("issues"),
                "qa_suggestions": qa.get("suggestions"),
                "confidence": 0.8 if verdict == "PASS" else 0.6
            },
            "artifacts": {"qa_result": qa}
        }

   
