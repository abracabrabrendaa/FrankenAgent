#!/usr/bin/env python3
"""
ArticleClusterSummarizer_v2 - AI-powered article clustering and summarization (v2)

This agent implements article clustering and summarization using the v2 BaseAgent
infrastructure and collaboration patterns.
"""

from typing import Dict, Any, List
from core.agents.core.infra.agno_base import BaseAgent
import time
from datetime import datetime

class ArticleClusterSummarizer_v2(BaseAgent):
    """V2 agent for summarizing clusters of articles by search term"""
    
    def __init__(self, **kwargs):
        super().__init__(
            name="ArticleClusterSummarizer_v2",
            role="Summarizes clusters of articles by search term",
            goal="Generate executive summaries and analysis for article clusters",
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
        try:
            # Extract inputs from context
            articles = ctx["input"].get("articles") or ctx["input"].get("parsed_entries") or ctx["input"].get("filtered_articles")
            current_cluster_name = ctx["input"].get("current_cluster_name")
            
            # Validate inputs
            if not current_cluster_name:
                return {
                    "reply": "Error: current_cluster_name is required",
                    "artifacts": {},
                    "metadata": {"error": "Missing current_cluster_name"}
                }
            
            if not isinstance(articles, list):
                return {
                    "reply": "Error: articles must be a list",
                    "artifacts": {},
                    "metadata": {"error": "Invalid articles format"}
                }
            
            # Filter out articles with empty summaries/content to prevent crashes
            filtered_articles = []
            skipped_count = 0
            
            for article in articles:
                has_url = "url" in article or "link" in article
                has_content = "content" in article or "summary" in article
                has_title = "title" in article
                
                if not (has_url and has_content and has_title):
                    skipped_count += 1
                    continue

                content = article.get("content") or article.get("summary", "")
                if not content.strip():
                    skipped_count += 1
                    continue
                    
                filtered_articles.append(article)
            
            if skipped_count > 0:
                print(f"🔍 Filtered out {skipped_count} articles with empty content or missing fields")
                print(f"📰 Proceeding with {len(filtered_articles)} valid articles")
            
            # Handle case where no relevant articles were found
            if not filtered_articles:
                print(f"⚠️  No relevant articles found for cluster: {current_cluster_name}")
                markdown = f"""# Article Cluster Summary: {current_cluster_name}

## Executive Summary
No relevant articles were found for this cluster based on the current search criteria.

## Individual Summaries
No articles to summarize.

## Analysis
No articles were found matching the keywords for this cluster. This could indicate:
- The search terms may need adjustment
- The RSS feeds may not contain recent content on this topic
- The relevance threshold may be too high
"""
                print("✅ Empty markdown summary generated.")
                return {
                    "reply": markdown,
                    "artifacts": {"summary_md": markdown},
                    "metadata": {"cluster_name": current_cluster_name, "article_count": 0}
                }
            
            # Generate summaries for each article
            article_summaries = []
            for article in filtered_articles:
                summary = await self._summarize_article(article, ctx)
                article_summaries.append(summary)
            
            # Generate executive summary
            executive_summary = await self._generate_executive_summary(current_cluster_name, article_summaries, ctx)
            
            # Generate analysis
            analysis = await self._generate_analysis(current_cluster_name, article_summaries, ctx)
            
            # Combine into final markdown
            markdown = f"""# Article Cluster Summary: {current_cluster_name}

## Executive Summary
{executive_summary}

## Individual Summaries
{chr(10).join(article_summaries)}

## Analysis
{analysis}
"""
            
            print("✅ Markdown summary generated successfully.")
            
            # DEBUG: Print what we're returning for effects system
            result = {
                "reply": markdown,
                "artifacts": {
                    "summary_md": markdown,
                    "current_cluster_name": current_cluster_name,
                    "article_count": len(filtered_articles)
                },
                "metadata": {
                    "cluster_name": current_cluster_name,
                    "article_count": len(filtered_articles),
                    "skipped_count": skipped_count
                }
            }
            
            return result
            
        except Exception as e:
            error_msg = f"Error in ArticleClusterSummarizer_v2: {str(e)}"
            print(f"❌ {error_msg}")
            return {
                "reply": error_msg,
                "artifacts": {},
                "metadata": {"error": str(e)}
            }

    async def _summarize_article(self, article: Dict[str, str], ctx: Dict[str, Any]) -> str:
        """Summarize a single article"""
        title = article["title"]
        url = article.get("url") or article.get("link")
        content = article.get("content") or article.get("summary")

        current_date = datetime.now()
        current_year = current_date.year
        current_month = current_date.strftime("%B")
        
        prompt = f"""
        Summarize the following article in 3–4 sentences. You are in the year {current_year} in {current_month}. It is no longer 2024.
        Include the title and URL.

        Title: {title}
        URL: {url}
        Content: {content}
        """

        for attempt in range(3):
            try:
                print(f"🧪 LLM call for: {title}")
                # Use the inference service from context
                summary = await ctx["svc"]["inference"].call(
                    agent_name=self.name,
                    content=prompt,
                    operation="chat"
                )
                return f"### [{title}]({url})\n\n{str(summary).strip()}\n"
            except Exception as e:
                delay = 2 ** attempt
                print(f"⚠️ LLM failed (attempt {attempt + 1}) — retrying in {delay}s: {e}")
                time.sleep(delay)
        raise RuntimeError(f"Failed to summarize: {title}")

    async def _generate_executive_summary(self, cluster_name: str, summaries: List[str], ctx: Dict[str, Any]) -> str:
        """Generate executive summary for the cluster"""
        prompt = f"""
        Generate a 2-3 sentence executive summary for a cluster of articles about {cluster_name}.
        
        Article summaries:
        {chr(10).join(summaries[:5])}  # Use first 5 for summary
        
        Focus on:
        - Key trends or themes
        - Overall significance
        - Main takeaways for readers
        """
        
        try:
            summary = await ctx["svc"]["inference"].call(
                agent_name=self.name,
                content=prompt,
                operation="chat"
            )
            return str(summary).strip()
        except Exception as e:
            print(f"⚠️ Failed to generate executive summary: {e}")
            return f"Analysis of {len(summaries)} articles related to {cluster_name}."

    async def _generate_analysis(self, cluster_name: str, summaries: List[str], ctx: Dict[str, Any]) -> str:
        """Generate analysis of the cluster"""
        prompt = f"""
        Analyze this cluster of articles about {cluster_name} and provide insights.
        
        Article summaries:
        {chr(10).join(summaries)}
        
        Provide analysis covering:
        - Emerging trends
        - Key insights
        - Implications for the field
        - Future outlook
        """
        
        try:
            analysis = await ctx["svc"]["inference"].call(
                agent_name=self.name,
                content=prompt,
                operation="chat"
            )
            return str(analysis).strip()
        except Exception as e:
            print(f"⚠️ Failed to generate analysis: {e}")
            return f"Analysis of {len(summaries)} articles in the {cluster_name} cluster."
