#!/usr/bin/env python3
"""
Autogen Framework Policy - handles Autogen-specific event interpretation
"""

from typing import Dict, Any, Optional
from core.tools.logging.sinks.frameworks.base import FrameworkPolicy
from core.tools.logging.sinks.aggregator import RunAgg


class AutogenPolicy(FrameworkPolicy):
    """Policy for Autogen framework events"""
    
    name = "autogen"
    
    def is_start(self, event: Dict[str, Any]) -> bool:
        """Check if event represents workflow start"""
        return event.get("kind") in ["collaboration_start"]
    
    def is_end(self, event: Dict[str, Any]) -> bool:
        """Check if event represents workflow end"""
        return event.get("kind") in ["collaboration_completion"]
    
    def resolve_session_id(self, event: Dict[str, Any]) -> Optional[str]:
        """Extract session ID from event"""
        for field in ["session_id", "collaboration_id"]:
            val = event.get(field)
            if val:
                return str(val)
        return None
    
    def is_llm_final(self, event: Dict[str, Any]) -> bool:
        """Check if event is a final (non-streaming) LLM response"""
        if event.get("kind") != "llm_response":
            return False
        # Only count final responses, ignore streaming deltas
        return event.get("status") != "streaming"
    
    def extract_llm(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract LLM fields: {agent, model, tp, tc, cost}"""
        if not self.is_llm_final(event):
            return None
            
        # Extract agent name with fallbacks
        agent = (event.get("agent_name") or 
                event.get("agent") or 
                "unknown")
        
        # Extract model with fallbacks
        model = (event.get("model") or 
                event.get("model_name"))
        
        # Extract token counts
        tp = self._to_int(event.get("tokens_prompt"))
        tc = self._to_int(event.get("tokens_completion"))
        cost = self._to_float(event.get("cost_estimate"))
        
        return {
            "agent": agent,
            "model": model,
            "tp": tp,
            "tc": tc,
            "cost": cost
        }
    
    def workflow_name(self, event: Dict[str, Any]) -> Optional[str]:
        """Extract workflow name from start event"""
        return event.get("workflow_name")
    
    def hints(self, event: Dict[str, Any], agg: RunAgg) -> None:
        """Apply framework-specific hints to aggregator"""
        kind = event.get("kind")
        
        # Track turn numbers
        if "turn_number" in event:
            agg.set_turn(event.get("turn_number"))
        
        # Track final turn from completion events
        if kind == "collaboration_completion" and "final_turn" in event:
            agg.set_turn(event.get("final_turn"))
        
        # Track errors
        if kind == "error":
            msg = event.get("error") or event.get("message")
            agg.note_error(msg)
        
        # Track metadata
        if isinstance(event.get("meta"), dict):
            agg.merge_meta(event["meta"])
    
    def expose(self, agg: RunAgg) -> Dict[str, Any]:
        """Return framework-specific summary fields"""
        return {
            "turns": agg.max_turn,
            "session_id": agg.id  # Autogen uses session_id
        }
    
    def _to_int(self, v) -> int:
        """Convert value to int with fallback to 0"""
        try:
            if v is None:
                return 0
            return int(v)
        except Exception:
            return 0
    
    def _to_float(self, v) -> Optional[float]:
        """Convert value to float with fallback to None"""
        try:
            if v is None:
                return None
            return float(v)
        except Exception:
            return None
