#!/usr/bin/env python3
"""
IdeaGenerator_v2 - AI-powered idea generation (corev2)

This agent implements idea generation using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent


class IdeaGenerator_v2(BaseAgent):
    """
    Dual-mode idea generator agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="IdeaGenerator_v2",
            role="blog idea generator",
            goal="Generate thought-provoking blog ideas for business audiences focused on M&A, automation, GTM strategies, and innovation",
            backstory="You are an expert business strategist and content creator who specializes in generating unique, professional blog ideas. You excel at creating thought-provoking content that avoids clichés and simplistic approaches, focusing instead on strategic business value.",
            **kwargs
        )

    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning – identical for both modes.
        ---------------------------------------------------
        ctx structure (prepared by adapters in BaseAgent):
            ctx["user_text"]         – user's raw request (standardized)
            ctx["input"]             – raw inputs dict or {"content": "..."}
            ctx["meta"]["mode"]      ∈ {"workflow", "chat"}
            ctx["state"]             – agent's persistent state
        """
        
        # Extract inputs from context
        user_preferences = ctx["input"].get("user_preferences", {})
        previous_topics = ctx["input"].get("previous_topics", [])
        
        # Convert to strings for prompt if they're not already
        user_prefs_str = str(user_preferences) if user_preferences else ""
        prev_topics_str = str(previous_topics) if previous_topics else ""
        
        # Create structured prompt
        prompt = f"""
        Generate 1 unique, professional blog idea for a business audience interested in:
        - Mergers & Acquisitions
        - Automation
        - Go-To-Market Strategies
        - Innovation
        
        User Preferences: {user_prefs_str}
        Previous Topics: {prev_topics_str}
        
        Requirements:
        1. Each idea must be distinct and thought-provoking
        2. Avoid clichés and simplistic approaches
        3. Focus on strategic business value
        4. Include potential angles for deeper exploration
        
        Format each idea as:
        - Title: [Catchy but professional title]
        - Concept: [1-2 sentence description]
        - Key Questions: [2-3 thought-provoking questions the article would address]
        
        Also suggest next steps for developing the most promising idea.
        """
        
        # Call LLM via service
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        
        # Handle response properly (could be dict or string)
        if isinstance(response, dict):
            blog_ideas = response.get("content", str(response))
        else:
            blog_ideas = str(response)
        
        if not blog_ideas or not blog_ideas.strip():
            blog_ideas = "No blog ideas generated - please try again"
        
        # Generate next steps
        next_steps = "Review the generated idea and proceed to outline creation"
        
        return {
            "reply": f"Generated blog idea:\n\n{blog_ideas}",
            "artifacts": {
                "blog_ideas": blog_ideas,
                "next_steps": next_steps
            },
            "metadata": {
                "action": "idea_generation",
                "ideas_count": 1,
                "mode": ctx["meta"]["mode"]
            }
        }
