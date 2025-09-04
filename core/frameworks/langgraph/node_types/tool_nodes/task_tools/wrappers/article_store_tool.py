#!/usr/bin/env python3
"""
Article Store Tool - Simple article storage operations
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.article_store import ArticleStore
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.transformation_registry import DataTransformationRegistry
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_article_store_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the article store tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "store_articles")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Article store tool execution"""
        try:
            # Create article store tool instance
            tool = ArticleStoreTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "store_articles":
                result = await tool.store_articles(inputs)
            elif operation == "get_articles":
                result = await tool.get_articles(inputs)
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


class ArticleStoreTool:
    """Simple article storage - pure business logic"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.store = ArticleStore()
        self.transformation_registry = DataTransformationRegistry()

    async def store_articles(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Store articles and return IDs - simple implementation"""
        articles = data.get("articles", [])
        if not articles:
            return {
                "article_ids": [],
                "total_stored": 0,
                "store_stats": self.store.get_store_stats()
            }
        
        # Clean articles if transformation available
        clean_func = self.transformation_registry.get_transformation("clean_rss_entries")
        if clean_func:
            articles = clean_func(articles)
        
        # Store articles and get IDs
        article_ids = []
        for article in articles:
            article_id = self.store.add_article(article)
            article_ids.append(article_id)
        
        return {
            "article_ids": article_ids,
            "total_stored": len(article_ids),
            "store_stats": self.store.get_store_stats()
        }
    
    async def get_articles(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get articles by IDs - simple implementation"""
        article_ids = data.get("article_ids", [])
        if not article_ids:
            return {
                "articles": [],
                "requested_count": 0,
                "retrieved_count": 0
            }
        
        articles = self.store.get_valid_articles(article_ids)
        return {
            "articles": articles,
            "requested_count": len(article_ids),
            "retrieved_count": len(articles)
        }


# Module-level registration (executes on import)
get_workflow_task_registry().register("article_store_tool", build_article_store_tool) 