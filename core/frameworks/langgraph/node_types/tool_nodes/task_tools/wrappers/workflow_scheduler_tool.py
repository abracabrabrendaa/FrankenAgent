#!/usr/bin/env python3
"""
Workflow Scheduler Tool - Simple workflow scheduling operations
"""

import subprocess
from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_workflow_scheduler_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the workflow scheduler tool callable"""
    
    # Capture per-tool config here
    config.get("task_prefix", "Workflow_")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Workflow scheduler tool execution"""
        try:
            # Create workflow scheduler tool instance
            tool = WorkflowSchedulerTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Determine operation from config or inputs
            operation = config.get("operation", "list_scheduled_tasks")
            
            # Execute the appropriate operation
            if operation == "schedule_workflow":
                result = await tool.schedule_workflow(inputs)
            elif operation == "schedule_all_workflows":
                result = await tool.schedule_all_workflows(inputs)
            elif operation == "list_scheduled_tasks":
                result = await tool.list_scheduled_tasks(inputs)
            elif operation == "delete_scheduled_task":
                result = await tool.delete_scheduled_task(inputs)
            elif operation == "get_workflow_config":
                result = await tool.get_workflow_config(inputs)
            else:
                result = {"status": "error", "message": f"Unknown operation: {operation}"}
            
            return result
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "operation": config.get("operation", "unknown")
            }
    
    return run


class WorkflowSchedulerTool:
    """Simple workflow scheduling operations"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.task_prefix = self.config.get("task_prefix", "Workflow_")
    
    async def schedule_workflow(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule a specific workflow"""
        workflow_name = data.get("workflow_name")
        if not workflow_name:
            raise ValueError("workflow_name is required")
        
        task_name = f"{self.task_prefix}{workflow_name}"
        batch_path = f"C:\\mvp\\run_workflow_{workflow_name}.bat"
        
        # Create simple batch file
        batch_content = """@echo off
cd /d "C:\\mvp"
call venv\\Scripts\\activate.bat
python core\\workflows\\news\\rss_final_test_runner.py
"""
        
        with open(batch_path, 'w') as f:
            f.write(batch_content)
        
        # Create scheduled task
        cmd = ["schtasks", "/create", "/tn", task_name, "/tr", batch_path, "/sc", "daily", "/st", "16:30", "/f"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            return {"status": "success", "workflow_name": workflow_name, "task_name": task_name}
        else:
            return {"status": "error", "message": result.stderr}
    
    async def schedule_all_workflows(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule all workflows"""
        result = await self.schedule_workflow({"workflow_name": "rss_final"})
        return {"status": "completed", "results": {"rss_final": result}}
    
    async def list_scheduled_tasks(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """List all scheduled tasks"""
        cmd = ["schtasks", "/query", "/fo", "csv", "/nh"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            tasks = [line for line in result.stdout.strip().split('\n') if line and self.task_prefix in line]
            return {"status": "success", "tasks": tasks}
        else:
            return {"status": "error", "message": result.stderr}
    
    async def delete_scheduled_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Delete a scheduled task"""
        workflow_name = data.get("workflow_name")
        if not workflow_name:
            raise ValueError("workflow_name is required")
        
        task_name = f"{self.task_prefix}{workflow_name}"
        cmd = ["schtasks", "/delete", "/tn", task_name, "/f"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            return {"status": "success", "message": f"Deleted task: {task_name}"}
        else:
            return {"status": "error", "message": result.stderr}
    
    async def get_workflow_config(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Get workflow configuration"""
        workflow_name = data.get("workflow_name")
        if not workflow_name:
            raise ValueError("workflow_name is required")
        
        return {
            "status": "success",
            "workflow_name": workflow_name,
            "config": {"enabled": True, "schedule": {"days": ["monday", "wednesday", "friday"], "time": "16:30"}}
        }


# Module-level registration (executes on import)
get_workflow_task_registry().register("workflow_scheduler_tool", build_workflow_scheduler_tool) 