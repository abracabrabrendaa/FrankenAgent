#!/usr/bin/env python3
"""
Policy Registry - manages framework detection and policy selection
"""

from typing import Dict, Any, Optional
from core.tools.logging.sinks.frameworks.base import FrameworkPolicy
from core.tools.logging.sinks.frameworks.autogen import AutogenPolicy
from core.tools.logging.sinks.frameworks.langgraph import LangGraphPolicy
from core.tools.logging.sinks.frameworks.default import DefaultPolicy


class PolicyRegistry:
    """Registry for framework policies"""
    
    def __init__(self):
        self._policies: Dict[str, FrameworkPolicy] = {
            "autogen": AutogenPolicy(),
            "langgraph": LangGraphPolicy(),
            "default": DefaultPolicy(),
        }
    
    def for_event(self, event: Dict[str, Any]) -> FrameworkPolicy:
        """Get appropriate policy for an event"""
        framework = self._detect_framework(event)
        return self._policies.get(framework, self._policies["default"])
    
    def _detect_framework(self, event: Dict[str, Any]) -> str:
        """Detect framework from event content"""
        # Check explicit framework field
        fw = (event.get("framework") or "").lower()
        if fw in self._policies:
            return fw
        
        # Check event kind patterns
        kind = (event.get("kind") or "").lower()
        if kind.startswith("collaboration_") or kind.startswith("agent_"):
            return "autogen"
        if kind.startswith("workflow_") or kind.startswith("node_"):
            return "langgraph"
        
        return "default"
    
    def get_policy(self, name: str) -> Optional[FrameworkPolicy]:
        """Get policy by name"""
        return self._policies.get(name)
    
    def register_policy(self, name: str, policy: FrameworkPolicy) -> None:
        """Register a custom policy"""
        self._policies[name] = policy
