#!/usr/bin/env python3
"""
Framework Policy Protocol - defines interface for framework-specific event handling
"""

from typing import Protocol, Dict, Any, Optional
from core.tools.logging.sinks.aggregator import RunAgg


class FrameworkPolicy(Protocol):
    """Protocol for framework-specific event policies"""
    
    name: str  # "langgraph" | "autogen" | "default"
    
    def is_start(self, event: Dict[str, Any]) -> bool:
        """Check if event represents workflow start"""
        ...
    
    def is_end(self, event: Dict[str, Any]) -> bool:
        """Check if event represents workflow end"""
        ...
    
    def resolve_session_id(self, event: Dict[str, Any]) -> Optional[str]:
        """Extract session ID from event"""
        ...
    
    def is_llm_final(self, event: Dict[str, Any]) -> bool:
        """Check if event is a final (non-streaming) LLM response"""
        ...
    
    def extract_llm(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract LLM fields: {agent, model, tp, tc, cost}"""
        ...
    
    def workflow_name(self, event: Dict[str, Any]) -> Optional[str]:
        """Extract workflow name from start event"""
        ...
    
    def hints(self, event: Dict[str, Any], agg: RunAgg) -> None:
        """Apply framework-specific hints to aggregator (turns, nodes, errors, meta)"""
        ...
    
    def expose(self, agg: RunAgg) -> Dict[str, Any]:
        """Return framework-specific summary fields"""
        ...
