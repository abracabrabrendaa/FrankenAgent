#!/usr/bin/env python3
"""
Agent Registration Tool - Wraps register_generated_agent for workflow integration
"""

from typing import Dict, Any
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)

def build_agent_registration(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the agent registration tool callable"""
    
    # Capture per-tool config here
    config.get("api_base", "http://localhost:8000")
    float(config.get("timeout", 30.0))
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Agent registration tool execution"""
        try:
            inputs = ctx.get("inputs", {}) or {}
            # Support both wrapped and legacy shapes
            thread_id = ctx.get("thread_id") or inputs.get("thread_id")
            
            # Import the agent pipeline
            from core.agents.core.infra.agent_create.agent_pipeline import register_generated_agent
            
            # Extract required data from adapted inputs (wrapped first, then top-level)
            code = ctx.get("code") or inputs.get("code")
            metadata = ctx.get("metadata") or inputs.get("metadata")
            
            if not code:
                raise ValueError("code is required for agent registration")
            if not metadata:
                raise ValueError("metadata is required for agent registration")
            
            # Check if we should register based on conditions
            condition = config.get("condition", {})
            if condition:
                verdict = (ctx.get("verdict") or inputs.get("verdict") or "UNKNOWN").upper()
                if verdict == "REJECT":
                    return {"status": "skipped", "reason": "Agent rejected by QA"}
            
            # Register the agent using the existing pipeline
            file_path = register_generated_agent(code, metadata)
            
            result = {
                "file_path": file_path,
                "registration_status": "success",
                "agent_name": metadata.get("agent_name", "Unknown"),
                "version": metadata.get("version", "1.0.0")
            }
            return result
            
        except Exception as e:
            return {
                "file_path": "",
                "registration_status": "error",
                "agent_name": "",
                "version": "",
                "error": str(e)
            }
    
    return run


# Module-level registration (executes on import)
get_workflow_task_registry().register("agent_registration_tool", build_agent_registration) 