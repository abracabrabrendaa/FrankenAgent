#!/usr/bin/env python3
"""
RSS Parser Tool - Simple RSS feed fetching
"""

import asyncio
import json
import aiohttp
import feedparser
from typing import Dict, Any, Optional
from datetime import datetime
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_rss_fetcher_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the RSS parser tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "fetch_all")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """RSS parser tool execution"""
        try:
            # Create RSS parser tool instance
            tool = RSSParserTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "fetch_all":
                result = await tool.fetch_all(inputs)
            elif operation == "fetch_specific":
                result = await tool.fetch_specific(inputs)
            else:
                result = {"status": "error", "message": f"Unknown operation: {operation}"}
            
            return result
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "operation": operation
            }
    
    return run


class RSSParserTool:
    """Simple RSS feed fetching - pure business logic"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
    
    async def fetch_all(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch all RSS feeds - simple implementation"""
        config_path = data.get("config_path", "config/rss_feeds.json")
        
        try:
            # Load RSS config
            with open(config_path, 'r') as f:
                rss_config = json.load(f)
            
            # Get enabled feeds
            enabled_feeds = [feed for feed in rss_config["rss_feeds"] if feed.get("enabled", True)]
            
            if not enabled_feeds:
                return {"rss_entries": []}
            
            # Fetch feeds concurrently
            async with aiohttp.ClientSession() as session:
                tasks = [self._fetch_feed(session, feed) for feed in enabled_feeds]
                results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine all entries
            all_entries = []
            for i, result in enumerate(results):
                if isinstance(result, list):
                    all_entries.extend(result)
                else:
                    pass # Removed debug print
            
            return {"rss_entries": all_entries}
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"rss_entries": [], "error": str(e)}
    
    async def _fetch_feed(self, session: aiohttp.ClientSession, feed: Dict[str, Any]) -> list:
        """Fetch a single RSS feed"""
        try:
            async with session.get(feed["url"]) as response:
                if response.status == 200:
                    content = await response.text()
                    feed_data = feedparser.parse(content)
                    
                    entries = []
                    for entry in feed_data.entries[:50]:  # Limit to 50 entries
                        entries.append({
                            "title": entry.get("title", ""),
                            "link": entry.get("link", ""),
                            "summary": entry.get("summary", ""),
                            "published": entry.get("published", ""),
                            "feed_name": feed["name"],
                            "fetched_at": datetime.now().isoformat()
                        })
                    
                    return entries
                else:
                    return []
        except Exception:
            return []
    
    async def fetch_specific(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch a specific RSS feed"""
        feed_name = data.get("feed_name")
        if not feed_name:
            raise ValueError("feed_name is required")
        
        # For now, just return empty - can implement if needed
        return {"rss_entries": []}


# Module-level registration (executes on import)
get_workflow_task_registry().register("rss_fetcher_tool", build_rss_fetcher_tool) 