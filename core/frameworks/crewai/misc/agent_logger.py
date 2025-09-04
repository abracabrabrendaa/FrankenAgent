#!/usr/bin/env python3

import time
from typing import Any, Dict
from core.tools.logging.schema_utils import emit_validated

class AgentLogger:
    """Simple logging wrapper for CrewAI agents"""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.start_time = None
    
    def log_start(self, task_description: str):
        """Log agent task start"""
        self.start_time = time.time()
        emit_validated("agent_run",
                      agent_name=self.agent_name,
                      task=task_description,
                      success=True)
    
    def log_completion(self, input_count: int, output_count: int, output_preview: str = ""):
        """Log agent task completion with metrics"""
        duration_ms = int((time.time() - self.start_time) * 1000) if self.start_time else 0
        
        emit_validated("agent_run",
                      agent_name=self.agent_name,
                      task=f"Completed: {input_count} → {output_count}",
                      output_preview=output_preview,
                      duration_ms=duration_ms,
                      success=True) 