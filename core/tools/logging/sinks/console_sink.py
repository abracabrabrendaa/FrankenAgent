"""
Console sink for human-readable output

Provides formatted console output with emoji and structured information.
"""

import json
from typing import Dict, Any
from core.tools.logging.core.base import BaseSink

class ConsoleSink(BaseSink):
    """Human-readable console output"""
    expects_raw = False  # Console gets compacted data for readability
    
    def handle(self, event: Dict[str, Any]):
        event_type = event["type"]
        
        if event_type == "agent_run":
            agent_name = event.get("agent_name", "?")
            task = event.get("task", "?")
            success = event.get("success", True)
            duration_ms = event.get("duration_ms", 0)
            tokens = event.get("tokens_prompt", 0) + event.get("tokens_completion", 0)
            cost = event.get("cost_estimate", 0.0)
            status = "✅" if success else "❌"
            print(f"{status} 🤖 {agent_name}: {task}")
            print(f"   ⏱️  {duration_ms}ms | 🎯 {tokens} tokens | 💰 ${cost:.4f}")
            
        elif event_type == "debug":
            message = event.get("message", "?")
            category = event.get("category", "general")
            print(f"🔍 [DEBUG][{category.upper()}] {message}")
            
            
        else:
            # Generic event handling - handle JSON serialization here
            from core.tools.logging.utils.serializers import to_json_safe
            safe_event = to_json_safe(event)
            print(f"📝 {event_type.upper()}: {json.dumps(safe_event, indent=2)}") 