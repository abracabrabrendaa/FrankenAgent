#!/usr/bin/env python3
"""
BlogOutlineGenerator_v2 - AI-powered blog outline generation (corev2)

This agent implements blog outline generation using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent


class BlogOutlineGenerator_v2(BaseAgent):
    """
    Dual-mode blog outline generator agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="BlogOutlineGenerator_v2",
            role="blog outline generator",
            goal="Transform blog ideas into professional, thought leadership outlines for M&A, go-to-market, innovation, and automation",
            backstory="You are an expert content strategist who specializes in creating professional blog outlines. You excel at transforming raw ideas into structured, thought-provoking outlines that focus on strategic business value rather than simplistic approaches.",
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
        
        # Input validation with proper type handling
        blog_ideas = ctx["input"].get('blog_ideas', [])
        user_preferences = ctx["input"].get('user_preferences', {})
        
        # Extract the first idea from the list
        if isinstance(blog_ideas, list) and len(blog_ideas) > 0:
            blog_idea = blog_ideas[0]
            # If it's a dict, extract the title
            if isinstance(blog_idea, dict):
                blog_idea = blog_idea.get('title', str(blog_idea))
            else:
                blog_idea = str(blog_idea)
        else:
            blog_idea = str(blog_ideas) if blog_ideas else ''
        
        blog_idea = blog_idea.strip()
        
        if not blog_idea:
            return {
                "reply": "No blog ideas provided - cannot create outline",
                "artifacts": {
                    "blog_outline": "No blog ideas provided - cannot create outline",
                    "next_stage": "error"
                },
                "metadata": {
                    "action": "outline_generation",
                    "error": "No blog_ideas provided",
                    "mode": ctx["meta"]["mode"]
                }
            }
        
        # Generate dynamic prompt with examples and context protocol
        prompt = self._generate_prompt(blog_idea, user_preferences)
        
        # Call LLM via service
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        
        # Handle response properly (could be dict or string)
        if isinstance(response, dict):
            outline = response.get("content", str(response))
        else:
            outline = str(response)
        
        if not outline or not outline.strip():
            outline = "Failed to generate outline - please try again"
        
        # Generate next stage
        next_stage = "outline_complete"
        
        return {
            "reply": f"Generated blog outline:\n\n{outline}",
            "artifacts": {
                "blog_outline": outline,
                "next_stage": next_stage
            },
            "metadata": {
                "action": "outline_generation",
                "idea_processed": blog_idea[:100] + "..." if len(blog_idea) > 100 else blog_idea,
                "mode": ctx["meta"]["mode"]
            }
        }

    def _generate_prompt(self, blog_idea: str, user_preferences: Dict[str, Any]) -> str:
        """Generate the prompt for outline creation"""
        user_prefs_str = str(user_preferences) if user_preferences else ""
        
        return f"""
        Create a professional, thought leadership blog outline based on this idea:
        
        IDEA: {blog_idea}
        
        User Preferences: {user_prefs_str}
        
        Requirements:
        1. Create a structured outline with 3-5 main sections
        2. Focus on M&A, go-to-market, innovation, and automation themes
        3. Include intro, key points with examples, and conclusion
        4. Make it professional and business-focused
        5. Avoid cheesy or simplistic approaches
        6. Structure: Introduction, Main Points (3-5), Conclusion
        
        Format the outline clearly with:
        - Main sections as headers
        - Sub-points under each section
        - Brief descriptions of what each section will cover
        
        Return only the outline structure, no explanations.
        """
