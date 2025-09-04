#!/usr/bin/env python3
"""
RunAgg - Pure data aggregator for workflow runs.
Framework-agnostic, handles only data collection and summary generation.
"""

from typing import Dict, Any, Set, List, Optional, Union
from collections import defaultdict
import time


class RunAgg:
    """Pure data aggregator for workflow runs"""
    
    def __init__(self, session_id: str):
        self.id = session_id
        self.started_at: Optional[float] = None
        self.ended_at: Optional[float] = None
        self.workflow_name: Optional[str] = None
        self.framework: Optional[str] = None
        self.totals: Dict[str, Union[int, float]] = dict(llm_calls=0, tokens_prompt=0, tokens_completion=0, cost=0.0)
        self.agents: Dict[str, Dict[str, Any]] = defaultdict(lambda: dict(models=set(), llm_calls=0, tp=0, tc=0, cost=0.0))
        self.max_turn: int = 0
        self.node_names: Set[str] = set()
        self.errors: List[str] = []
        self.meta: Dict[str, Any] = {}

    def start(self, ts, name=None, framework=None):
        """Mark workflow start"""
        self.started_at = self.started_at or ts
        if name:
            self.workflow_name = name
        if framework:
            self.framework = framework

    def end(self, ts):
        """Mark workflow end"""
        self.ended_at = ts or time.time()

    def add_llm_final(self, agent, model, tp, tc, cost):
        """Add final LLM response (not streaming)"""
        a = self.agents[agent or "unknown"]
        if model:
            a["models"].add(str(model))
        a["llm_calls"] += 1
        a["tp"] += tp
        a["tc"] += tc
        a["cost"] += (cost or 0.0)
        
        self.totals["llm_calls"] += 1
        self.totals["tokens_prompt"] += tp
        self.totals["tokens_completion"] += tc
        if cost:
            self.totals["cost"] += cost

    def set_turn(self, n):
        """Set turn number (for Autogen)"""
        if n is not None:
            self.max_turn = max(self.max_turn, int(n))

    def add_node(self, name):
        """Add node name (for LangGraph)"""
        if name:
            self.node_names.add(str(name))

    def note_error(self, msg):
        """Record error message"""
        if msg:
            self.errors.append(str(msg))

    def merge_meta(self, d):
        """Merge metadata dictionary"""
        if isinstance(d, dict):
            self.meta |= d

    def _by_agent_index(self):
        """Create by_agent lookup map for back-compatibility"""
        idx = {}
        for name, d in self.agents.items():
            idx[name] = {
                "tokens": d["tp"] + d["tc"],
                "cost": round(d["cost"], 6),
                "runs": d["llm_calls"],
                "model": next(iter(d["models"])) if d["models"] else "unknown",
            }
        return idx

    def finish(self):
        """Generate final summary payload"""
        duration_ms = int(((self.ended_at or time.time()) - (self.started_at or time.time())) * 1000)
        
        # Build agents payload
        agents_payload = []
        for name, d in self.agents.items():
            agents_payload.append({
                "agent": name,
                "models": sorted(d["models"]),
                "llm_calls": d["llm_calls"],
                "tokens": {
                    "prompt": d["tp"],
                    "completion": d["tc"],
                    "total": d["tp"] + d["tc"],
                },
                "cost_estimate": round(d["cost"], 6),
            })

        # Core summary structure - pure and framework-agnostic
        summary = {
            "workflow_name": self.workflow_name or self.id,
            "framework": self.framework,
            "duration_ms": duration_ms,
            "total_events": self.totals["llm_calls"],  # Required by schema
            "agents": agents_payload,
            "tokens": {
                "prompt": self.totals["tokens_prompt"],
                "completion": self.totals["tokens_completion"],
                "total": self.totals["tokens_prompt"] + self.totals["tokens_completion"],
            },
            "llm_calls": self.totals["llm_calls"],
            "cost_estimate": round(self.totals["cost"], 6),
            "errors": self.errors,
            "meta": self.meta,
            # 👇 back-compat block your UI used before
            "summary": {
                "workflow_name": self.workflow_name or self.id,
                "token_usage": {
                    "total_tokens": self.totals["tokens_prompt"] + self.totals["tokens_completion"],
                    "total_cost": round(self.totals["cost"], 6),
                    "by_agent": self._by_agent_index(),
                }
            }
        }

        # Framework-specific extras will be injected by policy.expose()
        return summary
