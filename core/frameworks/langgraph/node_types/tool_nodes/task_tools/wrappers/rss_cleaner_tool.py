#!/usr/bin/env python3
"""
RSS Cleaner Tool - Pure business logic for RSS entry cleaning operations
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.transformation_registry import DataTransformationRegistry
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_rss_cleaner_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the RSS cleaner tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "clean_entries")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """RSS cleaner tool execution"""
        try:
            # Create RSS cleaner tool instance
            tool = RSSCleanerTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "clean_entries":
                result = await tool.clean_entries(inputs)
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


class RSSCleanerTool:
    """Pure business logic for RSS entry cleaning operations"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.registry = None
    
    def _get_registry(self) -> DataTransformationRegistry:
        """Get or create transformation registry instance"""
        if not self.registry:
            self.registry = DataTransformationRegistry()
        return self.registry
    
    async def clean_entries(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean RSS entries using transformation registry - pure business logic"""
        rss_entries = data.get("rss_entries", [])
        
        if not rss_entries:
            return {
                "rss_entries": [],
                "cleaned_count": 0,
                "original_count": 0
            }
        
        registry = self._get_registry()
        clean_func = registry.get_transformation("clean_rss_entries")
        
        if not clean_func:
            raise ValueError("clean_rss_entries transformation not found in registry")
        
        cleaned_entries = clean_func(rss_entries)
        
        return {
            "rss_entries": cleaned_entries,
            "cleaned_count": len(cleaned_entries),
            "original_count": len(rss_entries)
        }


# Module-level registration (executes on import)
get_workflow_task_registry().register("rss_cleaner_tool", build_rss_cleaner_tool) 