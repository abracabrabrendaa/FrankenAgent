"""
Guardrails sink for safety and compliance

Provides safety checks and compliance monitoring for workflows.
"""

from typing import Dict, Any
from core.tools.logging.core.base import BaseSink
from core.tools.logging.core.manager import get_logger

class GuardrailsSink(BaseSink):
    """Safety and compliance checks"""
    def __init__(self):
        self.token_limits = {
            "gpt-4": 8192,
            "gpt-3.5-turbo": 4096,
            "claude-3": 200000,
        }
        self.cost_thresholds = {
            "warning": 1.0,  # $1.00
            "critical": 10.0,  # $10.00
        }
        
    def handle(self, event: Dict[str, Any]):
        event_type = event["type"]
        
        # Check token usage
        if event_type == "agent_run":
            model = event.get("model", "")
            tokens = event.get("tokens_prompt", 0) + event.get("tokens_completion", 0)
            
            if model in self.token_limits:
                limit = self.token_limits[model]
                if tokens > limit * 0.9:  # 90% of limit
                    self._log_warning(f"High token usage: {tokens}/{limit} for {model}")
        
        # Check cost thresholds
        if event_type in ["agent_run", "workflow_end"]:
            cost = event.get("cost_estimate", 0.0)
            
            if cost > self.cost_thresholds["critical"]:
                self._log_critical(f"Critical cost threshold exceeded: ${cost:.4f}")
            elif cost > self.cost_thresholds["warning"]:
                self._log_warning(f"Cost threshold warning: ${cost:.4f}")
    
    def _log_warning(self, message: str):
        logger = get_logger()
        logger.emit("guardrail_warning", message=message, severity="warning")
    
    def _log_critical(self, message: str):
        logger = get_logger()
        logger.emit("guardrail_critical", message=message, severity="critical") 