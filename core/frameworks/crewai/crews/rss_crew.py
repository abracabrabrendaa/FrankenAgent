#!/usr/bin/env python3
"""
RSS Crew - Hybrid workflow using real RSS fetcher + CrewAI + real Slack
End-to-end integration with your existing tools
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from crew_rss_workflow import CrewArticleSummarizerAgent
from core.tools.node_types.tool_nodes.workflow_tool_registry import get_workflow_tool_registry
from crew_rss_workflow import CrewRSSParserAgent

async def load_search_clusters():
    """Load search terms and create a proper search_clusters structure"""
    search_terms_path = Path("core/workflows/news/search_terms_simple.json")
    try:
        with open(search_terms_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"✅ Loaded search terms from: {search_terms_path}")
        print(f"🔑 Search terms: {data['search_terms']}")
        
        # Create a proper search_clusters structure
        search_clusters = {
            "clusters": {
                "ai_tech": data['search_terms']
            }
        }
        print(f"📊 Created search_clusters: {search_clusters}")
        return search_clusters
    except Exception as e:
        print(f"❌ Error loading search terms: {e}")
        return {
            "clusters": {
                "ai_tech": ["AI", "machine learning"]
            }
        }

async def run_real_rss_fetch():
    """Run your real RSS fetcher tool"""
    print("📡 Running real RSS fetcher...")
    
    # Initialize workflow tool registry
    tool_registry = get_workflow_tool_registry()
    
    # Discover tools first
    tool_registry.discover_tools()
    
    # Get the RSS parser tool
    rss_tool = tool_registry.get_tool("rss_parser_tool")
    if not rss_tool:
        print("❌ RSS parser tool not found")
        return None
    
    # Run RSS fetch
    try:
        rss_result = await rss_tool.fetch_all({
            "config_path": "config/rss_feeds.json"
        })
        print(f"✅ RSS fetch completed: {len(rss_result.get('rss_entries', []))} entries")
        return rss_result
    except Exception as e:
        print(f"❌ RSS fetch failed: {e}")
        return None

async def run_real_slack_notification(summary_md: str):
    """Run your real Slack notification tool"""
    print("📱 Running real Slack notification...")
    
    # Initialize workflow tool registry
    tool_registry = get_workflow_tool_registry()
    
    # Get the notification tool
    notification_tool = tool_registry.get_tool("notification_tool")
    if not notification_tool:
        print("❌ Notification tool not found")
        return None
    
    # Run Slack notification
    try:
        slack_result = await notification_tool.send_message({
            "channel_type": "slack",
            "recipient": "#daily-news",
            "message": summary_md
        })
        print(f"✅ Slack notification sent: {slack_result}")
        return slack_result
    except Exception as e:
        print(f"❌ Slack notification failed: {e}")
        return None

async def run_crew_summarization(articles: list, cluster_name: str = "ai_tech", search_clusters: Optional[Dict[str, Any]] = None):
    """Run CrewAI summarization with real RSS parser logic"""
    print("🤖 Running CrewAI summarization...")
    
    try:
        # Create CrewAI RSS parser agent (for filtering)
        rss_parser = CrewRSSParserAgent()
        
        # Create CrewAI summarizer agent
        summarizer = CrewArticleSummarizerAgent()
        
        # Step 1: Use real RSS parser logic to filter and tag articles
        print(f"🔍 Using real RSS parser logic to filter {len(articles)} articles for cluster: {cluster_name}")
        
        # Prepare inputs for RSS parser
        parser_inputs = {
            "rss_entries": articles,
            "search_clusters": search_clusters
        }
        
        # Run RSS parser to get tagged articles
        parser_result = await rss_parser._run(parser_inputs)
        tagged_article_ids = parser_result.get("tagged_article_ids", [])
        
        print(f"✅ RSS parser found {len(tagged_article_ids)} relevant articles")
        
        if not tagged_article_ids:
            print("⚠️ No relevant articles found for this cluster")
            return f"# {cluster_name.replace('_', ' ').title()} News Summary\n\nNo relevant articles found for this cluster."
        
        # Step 2: Get the actual articles for summarization
        # Convert tagged article IDs back to full articles
        filtered_articles = []
        for tagged_article in tagged_article_ids:
            article_id = tagged_article.get("article_id")
            cluster_tags = tagged_article.get("cluster_tags", [])
            
            # Find the corresponding article in the original list
            if cluster_name in cluster_tags:
                # Extract index from article_id (e.g., "article_0001" -> 1)
                try:
                    index = int(article_id.split("_")[1])
                    if index < len(articles):
                        filtered_articles.append(articles[index])
                except (ValueError, IndexError):
                    print(f"⚠️ Could not find article for ID: {article_id}")
                    continue
        
        print(f"✅ Retrieved {len(filtered_articles)} articles for summarization")
        
        if not filtered_articles:
            print("⚠️ No articles retrieved for summarization")
            return f"# {cluster_name.replace('_', ' ').title()} News Summary\n\nNo articles could be retrieved for summarization."
        
        # Step 3: Run summarization with real logic
        summarizer_inputs = {
            "articles": filtered_articles,
            "current_cluster_name": cluster_name
        }
        
        # Run CrewAI summarizer agent
        summary_result = await summarizer._run(summarizer_inputs)
        summary_md = summary_result.get("summary_md", "")
        
        print(f"✅ CrewAI summarization completed: {len(summary_md)} characters")
        return summary_md
    except Exception as e:
        print(f"❌ CrewAI summarization failed: {e}")
        return None

async def run_rss_crew_hybrid():
    """
    Run the hybrid RSS workflow:
    Real RSS Fetcher → CrewAI Summarization → Real Slack Notification
    """
    print("🚀 Starting RSS Crew Hybrid Workflow")
    print("=" * 60)
    
    start_time = datetime.now()
    
    # Step 1: Load search clusters
    print("📋 Loading search clusters...")
    search_clusters = await load_search_clusters()
    
    # Step 2: Run real RSS fetcher
    print("📡 Step 1: Real RSS Fetcher")
    rss_result = await run_real_rss_fetch()
    if not rss_result:
        print("❌ RSS fetch failed, aborting workflow")
        return
    
    rss_entries = rss_result.get("rss_entries", [])
    print(f"📊 Retrieved {len(rss_entries)} RSS entries")
    
    # Step 3: Run CrewAI summarization
    print("🤖 Step 2: CrewAI Summarization")
    summary_md = await run_crew_summarization(rss_entries, "ai_tech", search_clusters)
    if not summary_md:
        print("❌ CrewAI summarization failed, aborting workflow")
        return
    
    # Step 4: Run real Slack notification
    print("📱 Step 3: Real Slack Notification")
    slack_result = await run_real_slack_notification(summary_md)
    if not slack_result:
        print("❌ Slack notification failed")
        return
    
    # Step 5: Summary
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print("=" * 60)
    print("✅ RSS Crew Hybrid Workflow Completed!")
    print(f"⏱️ Duration: {duration:.2f} seconds")
    print(f"📊 RSS entries processed: {len(rss_entries)}")
    print(f"📄 Summary length: {len(summary_md)} characters")
    print(f"📱 Slack notification: {slack_result}")
    print("=" * 60)
    
    return {
        "rss_entries": len(rss_entries),
        "summary_md": summary_md,
        "slack_result": slack_result,
        "duration": duration,
        "workflow_type": "rss_crew_hybrid"
    }

if __name__ == "__main__":
    # Run the hybrid workflow
    asyncio.run(run_rss_crew_hybrid()) 