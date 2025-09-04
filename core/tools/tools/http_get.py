#!/usr/bin/env python3
"""
HTTP GET Tool Builder
Example of a heavy tool that uses centralized DI helper for client reuse.
"""

import httpx
from core.tools.node_types.tool_nodes.workflow_tool_registry import (
    get_workflow_tool_registry, ToolCallable
)
from core.tools.runtime.di_utils import tool_scoped_get
from typing import Dict, Any


def build_http_get(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the HTTP GET tool callable"""
    
    # Capture per-tool config here
    base_url = config.get("base_url", "https://api.example.com")
    timeout = float(config.get("timeout", 30.0))
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """HTTP GET tool execution"""
        thread_id = ctx["thread_id"]
        path = ctx.get("path", "/")
        
        # Use centralized DI helper for client reuse
        async def create_client():
            return httpx.AsyncClient(base_url=base_url, timeout=timeout)
        
        client = await tool_scoped_get(
            thread_id, "http_client", (base_url, timeout), create_client
        )
        
        # Execute HTTP request
        resp = await client.get(path)
        
        return {"outputs": {"status": resp.status_code, "text": resp.text}}
    
    return run


# Module-level registration (executes on import)
get_workflow_tool_registry().register("http_get", build_http_get)
