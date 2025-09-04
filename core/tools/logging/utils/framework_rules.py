#!/usr/bin/env python3
"""
Framework Rules Utility - Shared logic for determining meaningful workflow events
Used by both EnvProbeListener and SummarySink to ensure consistent behavior
"""

import os
import json
from typing import Dict, Any, List, Optional

class FrameworkRulesUtil:
    """Utility for loading and applying framework-specific rules"""
    
    def __init__(self):
        self.schema_dir = "core/tools/logging/sinks/semantic_annotations"
        self.framework_configs = {
            "autogen": "autogen_framework.json",
            "langgraph": "langgraph_framework.json",
        }
        self._framework_rules_cache: Dict[str, Dict[str, Any]] = {}
        
        # Sensible defaults that work for both frameworks
        self.default_rules = {
            "start_events": ["workflow_start", "collaboration_start"],
            "end_events": ["workflow_end", "collaboration_completion"],
            "session_id_fields": ["session_id", "workflow_id", "collaboration_id"],
        }

    def detect_framework(self, event: Dict[str, Any]) -> str:
        """Detect framework from event content"""
        fw = (event.get("framework") or "").lower()
        if fw in self.framework_configs:
            return fw
            
        kind = (event.get("kind") or "").lower()
        if kind.startswith("collaboration_") or kind.startswith("agent_"):
            return "autogen"
        if kind.startswith("workflow_") or kind.startswith("node_"):
            return "langgraph"
        return "default"

    def load_rules(self, framework: str) -> Dict[str, Any]:
        """Load framework-specific rules, falling back to defaults"""
        if framework in self._framework_rules_cache:
            return self._framework_rules_cache[framework]
            
        if framework == "default" or framework not in self.framework_configs:
            return self.default_rules

        path = os.path.join(self.schema_dir, self.framework_configs[framework])
        try:
            if os.path.exists(path):
                with open(path, "r") as f:
                    rules = json.load(f)
                # Merge with defaults to fill gaps
                merged = self._merge_rules(self.default_rules, rules)
                self._framework_rules_cache[framework] = merged
                return merged
        except Exception:
            pass
        return self.default_rules

    def _merge_rules(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge rule dictionaries"""
        out = dict(base)
        for k, v in override.items():
            if isinstance(v, dict) and isinstance(base.get(k), dict):
                out[k] = self._merge_rules(base[k], v)
            else:
                out[k] = v
        return out

    def get_rules_for_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Get framework rules for a specific event"""
        framework = self.detect_framework(event)
        return self.load_rules(framework)

    def is_workflow_boundary_event(self, event: Dict[str, Any]) -> bool:
        """Check if event represents a workflow boundary (start/end)"""
        kind = event.get("kind")
        if not kind:
            return False
            
        rules = self.get_rules_for_event(event)
        start_events = set(rules.get("start_events", []))
        end_events = set(rules.get("end_events", []))
        
        return kind in start_events or kind in end_events

    def get_session_id(self, event: Dict[str, Any]) -> Optional[str]:
        """Extract session ID from event using framework rules"""
        rules = self.get_rules_for_event(event)
        for field in rules.get("session_id_fields", []):
            val = event.get(field)
            if val:
                return str(val)
        return None

# Global instance for reuse
framework_rules = FrameworkRulesUtil()
