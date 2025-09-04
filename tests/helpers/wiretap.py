# tests/helpers/wiretap.py
import time
from typing import Any, Dict, List, Optional
from core.tools.logging.base import BaseSink

class WiretapSink(BaseSink):
    """
    Non-intrusive sink that records a bounded trace of the event pipeline.
    Attach it next to SummarySink to see if finals & end events make it through.
    """
    def __init__(self, session_key: str, session_id: str, keep: int = 200):
        super().__init__()
        self.session_key = session_key          # "workflow_id" for LangGraph
        self.session_id = session_id            # e.g., "WF1"
        self.keep = keep
        self.events: List[Dict[str, Any]] = []

    def handle(self, event: Dict[str, Any]):
        # Only record events for the session we care about
        if event.get(self.session_key) != self.session_id:
            return
        k = event.get("kind")
        if k in {"workflow_start","llm_response","workflow_end","workflow_summary","error"}:
            # Keep a concise snapshot
            self.events.append({
                "ts": event.get("ts") or time.time(),
                "kind": k,
                "agent_name": event.get("agent_name"),
                "model": event.get("model"),
                "status": event.get("status"),
                "tokens_prompt": event.get("tokens_prompt"),
                "tokens_completion": event.get("tokens_completion"),
                "cost_estimate": event.get("cost_estimate"),
            })
            # Bound memory
            if len(self.events) > self.keep:
                self.events.pop(0)

    def flush(self):
        """Flush any buffered events - no-op for wiretap"""
        pass

    # Convenience helpers
    def seen(self, kind: str) -> bool:
        return any(e["kind"] == kind for e in self.events)

    def finals(self) -> List[Dict[str, Any]]:
        # Finals are llm_response events whose status != "streaming"
        return [e for e in self.events if e["kind"] == "llm_response" and e["status"] != "streaming"]

    def latest_summary(self) -> Optional[Dict[str, Any]]:
        for e in reversed(self.events):
            if e["kind"] == "workflow_summary":
                return e
        return None

    def dump(self) -> List[Dict[str, Any]]:
        return list(self.events)
