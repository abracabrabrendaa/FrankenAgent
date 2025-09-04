#!/usr/bin/env python3
"""
Write File Tool - Simple file writing operations using builder pattern
"""

from typing import Dict, Any
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_write_file_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the write file tool callable"""
    
    # Capture per-tool config here
    encoding = config.get("encoding", "utf-8")
    float(config.get("timeout", 30.0))
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Write file tool execution"""
        path = ""
        content = ""
        
        try:
            ctx["thread_id"]
            
            # Extract required data from inputs
            path = ctx.get("path", "")
            content = ctx.get("content", "")
            
            if not path:
                raise ValueError("path is required for file writing")
            if not content:
                raise ValueError("content is required for file writing")
            
            # Write the file
            with open(path, "w", encoding=encoding) as f:
                f.write(content)
            
            return {
                "status": "success",
                "path": path,
                "encoding": encoding,
                "content_length": len(content)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "path": path,
                "error": str(e)
            }
    
    return run


# Module-level registration (executes on import)
get_workflow_task_registry().register("write_file_tool", build_write_file_tool) 