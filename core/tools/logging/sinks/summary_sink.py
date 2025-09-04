#!/usr/bin/env python3
"""
End-Run Summary Sink - streamlined, policy-driven aggregator.
- Per-agent tokens/models
- Run totals (tokens, cost, calls)
- Framework-specific exposure (turns/nodes)
- Final-only LLM counting to avoid double counting
"""

from typing import Dict, Any, Optional
import time

from core.tools.logging.core.base import BaseSink
from core.tools.logging.core.manager import get_logger
from core.tools.logging.sinks.aggregator import RunAgg
from core.tools.logging.sinks.frameworks.registry import PolicyRegistry


class SummarySink(BaseSink):
    expects_raw = False  # Summary sink gets compacted data for aggregation
    
    def __init__(self) -> None:
        super().__init__()
        self._runs: Dict[str, RunAgg] = {}
        self._policies = PolicyRegistry()
        self._run_to_session: Dict[str, str] = {}  # NEW: map run_id -> session_id
    
    @property
    def _S(self):
        """Backward compatibility: expose _runs for existing tests"""
        return self._runs

    def _resolve_session_id(self, event: Dict[str, Any], policy) -> Optional[str]:
        """Resolve session ID with run_id fallback for LangGraph"""
        # Prefer run_id -> session_id mapping if present (LangGraph case)
        rid = event.get("run_id")
        if rid and rid in self._run_to_session:
            return self._run_to_session[rid]
        # Fall back to policy's native logic
        return policy.resolve_session_id(event)

    def handle(self, event: Dict[str, Any]):
        """Handle an event using framework-specific policies"""
        kind = event.get("kind")
        if not kind:
            return

        # Get appropriate policy for this event
        policy = self._policies.for_event(event)
        
        # Resolve session ID with run_id fallback
        sid = self._resolve_session_id(event, policy)
        if not sid:
            return

        # Get or create aggregator for this session
        agg = self._runs.setdefault(sid, RunAgg(sid))
        ts = event.get("ts") or time.time()

        # Handle workflow lifecycle
        if policy.is_start(event):
            agg.start(ts, name=policy.workflow_name(event), framework=policy.name)
            # Capture run_id -> session_id mapping for LangGraph
            rid = event.get("run_id")
            if rid:
                self._run_to_session[rid] = sid

        # Handle LLM responses
        if policy.is_llm_final(event):
            llm_fields = policy.extract_llm(event)
            if llm_fields:
                agg.add_llm_final(**llm_fields)

        # Apply framework-specific hints (turns, nodes, errors, meta)
        policy.hints(event, agg)

        # Handle workflow completion
        if policy.is_end(event):
            agg.end(ts)
            payload = agg.finish() | policy.expose(agg)
            
            # Clean up run_id mapping for this session
            for rid, session_id in list(self._run_to_session.items()):
                if session_id == sid:
                    del self._run_to_session[rid]
            
            # Debug logging
            get_logger().emit("debug", 
                     message=f"SummarySink: Emitting summary for session {sid}", 
                     workflow_name=agg.workflow_name,
                     framework=agg.framework,
                     node_count=len(agg.node_names),
                     agent_count=len(agg.agents),
                     total_llm_calls=agg.totals["llm_calls"],
                     total_tokens=agg.totals["tokens_prompt"] + agg.totals["tokens_completion"],
                     total_cost=agg.totals["cost"])
            
            # Emit summary and clean up
            # Add routing keys for DisplaySink to process the event
            routing_keys = {}
            if sid:
                routing_keys["thread_id"] = sid
                routing_keys["run_id"] = sid
            elif event.get("run_id"):
                routing_keys["thread_id"] = event["run_id"]
                routing_keys["run_id"] = event["run_id"]
            
            get_logger().emit("workflow_summary", origin="summary_sink", **routing_keys, **payload)
            del self._runs[sid]
