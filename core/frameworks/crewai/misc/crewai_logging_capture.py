#!/usr/bin/env python3

import time
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

class CrewAILoggingCapture:
    """
    CrewAI Logging Capture using built-in callback system
    Captures agent outputs, task results, and execution details
    """
    
    def __init__(self, workflow_name: str):
        self.workflow_name = workflow_name
        self.start_time = None
        self.agent_outputs = []
        self.task_results = []
        self.execution_logs = []
        self.final_result = ""
        
        # Create logs directory
        self.logs_dir = Path("crew_core/workflow_logs")
        self.logs_dir.mkdir(exist_ok=True)
    
    def capture_workflow_start(self):
        """Capture workflow start"""
        self.start_time = time.time()
        print(f"🚀 WORKFLOW START: {self.workflow_name}")
    
    def step_callback(self, step_data: Any):
        """
        CrewAI step callback - called after each agent step
        This is the key integration point with CrewAI's event system
        """
        # Handle different types of step_data (ToolResult, dict, etc.)
        if hasattr(step_data, 'tool_name'):
            # ToolResult object
            step_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "tool_result",
                "tool_name": getattr(step_data, 'tool_name', 'unknown'),
                "tool_args": getattr(step_data, 'tool_args', {}),
                "tool_result": getattr(step_data, 'tool_result', ''),
                "status": "success" if not getattr(step_data, 'error', None) else "error",
                "error": getattr(step_data, 'error', None)
            }
        elif isinstance(step_data, dict):
            # Dictionary data
            step_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "agent_step",
                "agent": step_data.get("agent", {}).get("name", "unknown"),
                "task": step_data.get("task", {}).get("description", "unknown"),
                "input": step_data.get("input", ""),
                "output": step_data.get("output", ""),
                "tools_used": step_data.get("tools_used", []),
                "execution_time": step_data.get("execution_time", 0),
                "status": step_data.get("status", "unknown")
            }
        else:
            # Unknown type - convert to string
            step_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "unknown",
                "raw_data": str(step_data),
                "data_type": type(step_data).__name__
            }
        
        self.agent_outputs.append(step_info)
        print(f"📝 STEP CAPTURED: {step_info.get('agent', step_info.get('tool_name', 'unknown'))} - {len(str(step_info.get('output', step_info.get('tool_result', ''))))} chars")
    
    def task_callback(self, task_data: Any):
        """
        CrewAI task callback - called after each task completion
        """
        # Handle different types of task_data (TaskOutput, dict, etc.)
        if hasattr(task_data, 'result'):
            # TaskOutput object
            task_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "task_completion",
                "task_description": getattr(task_data, 'description', 'unknown'),
                "agent": getattr(task_data, 'agent_name', 'unknown'),
                "result": getattr(task_data, 'result', ''),
                "execution_time": getattr(task_data, 'execution_time', 0),
                "status": "success" if not getattr(task_data, 'error', None) else "error",
                "error": getattr(task_data, 'error', None)
            }
        elif isinstance(task_data, dict):
            # Dictionary data
            task_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "task_completion",
                "task_description": task_data.get("description", "unknown"),
                "agent": task_data.get("agent", {}).get("name", "unknown"),
                "result": task_data.get("result", ""),
                "execution_time": task_data.get("execution_time", 0),
                "status": task_data.get("status", "unknown")
            }
        else:
            # Unknown type - convert to string
            task_info = {
                "timestamp": datetime.now().isoformat(),
                "step_type": "task_completion",
                "raw_data": str(task_data),
                "data_type": type(task_data).__name__
            }
        
        self.task_results.append(task_info)
        print(f"📋 TASK CAPTURED: {task_info.get('agent', 'unknown')} - {len(str(task_info.get('result', '')))} chars")
    
    def capture_final_result(self, result: str):
        """Capture final workflow result"""
        self.final_result = result
        print(f"📋 CAPTURING: Final result ({len(result)} characters)")
    
    def save_raw_outputs(self):
        """Save all captured outputs to file"""
        total_duration = time.time() - self.start_time if self.start_time else 0
        
        raw_data = {
            "workflow": self.workflow_name,
            "start_time": self.start_time,
            "total_duration": round(total_duration, 2),
            "agent_outputs": self.agent_outputs,
            "task_results": self.task_results,
            "execution_logs": self.execution_logs,
            "final_result": self.final_result,
            "summary": {
                "total_steps": len(self.agent_outputs),
                "total_tasks": len(self.task_results),
                "total_output_length": sum(len(str(a.get("output", ""))) for a in self.agent_outputs)
            }
        }
        
        filename = f'crew_core/workflow_logs/{self.workflow_name}_detailed_{int(time.time())}.json'
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, indent=2)
        
        print(f"💾 DETAILED OUTPUTS SAVED: {filename}")
        print(f"📊 CAPTURED: {len(self.agent_outputs)} agent steps, {len(self.task_results)} task completions")
        print(f"📝 TOTAL OUTPUT LENGTH: {raw_data['summary']['total_output_length']} characters")
    
    def get_crewai_config(self) -> Dict[str, Any]:
        """
        Return CrewAI configuration with logging enabled
        This is the key method that integrates with CrewAI's built-in logging
        """
        return {
            "step_callback": self.step_callback,
            "task_callback": self.task_callback,
            "output_log_file": f"crew_core/workflow_logs/{self.workflow_name}_crewai_{int(time.time())}.txt",
            "verbose": True
        } 