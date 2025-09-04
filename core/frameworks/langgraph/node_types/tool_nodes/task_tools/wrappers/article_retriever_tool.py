#!/usr/bin/env python3
"""
Article Retriever Tool - Simple article retrieval operations
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.article_store import ArticleStore
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_article_retriever_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the article retriever tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "get_articles")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Article retriever tool execution"""
        try:
            # Create article retriever tool instance
            tool = ArticleRetrieverTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "get_articles":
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


class ArticleRetrieverTool:
    """Simple article retrieval - pure business logic"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.store = ArticleStore()

    async def get_articles(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get articles by IDs - simple implementation"""
        article_ids = data.get("article_ids", [])
        current_cluster_name = data.get("current_cluster_name")
        
        if not article_ids:
            return {
                "articles": [],
                "current_cluster_name": current_cluster_name,
                "requested_count": 0,
                "retrieved_count": 0
            }
        
        articles = self.store.get_valid_articles(article_ids)
        return {
            "articles": articles,
            "current_cluster_name": current_cluster_name,
            "requested_count": len(article_ids),
            "retrieved_count": len(articles)
        }


# Module-level registration (executes on import)
get_workflow_task_registry().register("article_retriever_tool", build_article_retriever_tool) 