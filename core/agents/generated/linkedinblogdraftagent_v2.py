#!/usr/bin/env python3
"""
LinkedInBlogDraftAgent_v2 - AI-powered LinkedIn blog drafting (corev2)

This agent implements LinkedIn blog drafting using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any
from core.agents.core.infra.agno_base import BaseAgent


class LinkedInBlogDraftAgent_v2(BaseAgent):
    """
    Dual-mode LinkedIn blog draft agent.
    Uses a single `_brain` method; adapters translate ➜ workflow or chat.
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="LinkedInBlogDraftAgent_v2",
            role="LinkedIn blog draft creator",
            goal="Generate witty, smart, and accessible LinkedIn blog drafts (≤500 words) from outlines for a business audience",
            backstory="You are a professional business writer who specializes in creating engaging LinkedIn content. You excel at writing witty, smart, and accessible blog posts that resonate with business leaders and consultants while maintaining professional standards.",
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
        blog_outline = ctx["input"].get("blog_outline")
        user_preferences = ctx["input"].get("user_preferences", {})
        
        if not blog_outline or not isinstance(blog_outline, str):
            return {
                "reply": "Missing or invalid 'blog_outline' input.",
                "artifacts": {
                    "blog_draft": "Error: Missing blog outline",
                    "next_stage": "error"
                },
                "metadata": {
                    "action": "draft_creation",
                    "error": "Missing or invalid blog_outline",
                    "mode": ctx["meta"]["mode"]
                }
            }

        # Create the prompt for draft generation
        prompt = self._create_draft_prompt(blog_outline, user_preferences)
        
        # Call LLM via service
        response = await ctx["svc"]["inference"].call(
            agent_name=self.name, 
            content=prompt, 
            operation="chat"
        )
        
        # Handle response properly (could be dict or string)
        if isinstance(response, dict):
            blog_draft = response.get("content", str(response))
        else:
            blog_draft = str(response)
        
        if not isinstance(blog_draft, str):
            return {
                "reply": "LLM did not return a valid string for the blog draft.",
                "artifacts": {
                    "blog_draft": "Error: Invalid LLM response",
                    "next_stage": "error"
                },
                "metadata": {
                    "action": "draft_creation",
                    "error": "Invalid LLM response",
                    "mode": ctx["meta"]["mode"]
                }
            }

        # Word count verification
        word_count = len(blog_draft.strip().split())
        if word_count > 500:
            return {
                "reply": f"Generated blog draft exceeds 500 words (actual: {word_count}). Please regenerate with shorter content.",
                "artifacts": {
                    "blog_draft": blog_draft,
                    "word_count": word_count,
                    "next_stage": "error"
                },
                "metadata": {
                    "action": "draft_creation",
                    "error": f"Word count exceeded: {word_count}",
                    "mode": ctx["meta"]["mode"]
                }
            }

        # Generate next stage
        next_stage = "draft_complete"
        
        return {
            "reply": f"Generated LinkedIn blog draft ({word_count} words):\n\n{blog_draft}",
            "artifacts": {
                "blog_draft": blog_draft,
                "word_count": word_count,
                "next_stage": next_stage
            },
            "metadata": {
                "action": "draft_creation",
                "word_count": word_count,
                "outline_processed": blog_outline[:100] + "..." if len(blog_outline) > 100 else blog_outline,
                "mode": ctx["meta"]["mode"]
            }
        }

    def _create_draft_prompt(self, blog_outline: str, user_preferences: Dict[str, Any]) -> str:
        """Create the prompt for draft generation"""
        user_prefs_str = str(user_preferences) if user_preferences else ""
        
        return f"""
        You are a professional business writer creating a LinkedIn blog post.
        
        Given the following outline, write a witty, smart, and accessible draft for a business audience.
        The draft must be no more than 500 words.
        
        User Preferences: {user_prefs_str}
        
        Blog Outline:
        {blog_outline}
        
        Requirements:
        1. Be engaging, concise, and ensure the tone is suitable for LinkedIn
        2. Focus on business value and strategic insights
        3. Use professional but accessible language
        4. Include relevant examples or case studies if appropriate
        5. End with a compelling call-to-action or thought-provoking conclusion
        6. Maximum 500 words
        
        Please return only the draft text, no explanations or extra commentary.
        """
