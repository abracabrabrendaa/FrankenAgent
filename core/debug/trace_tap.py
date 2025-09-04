# core/debug/trace_tap.py
import time
import json
import uuid
import threading
from typing import Any, Dict, List

class TraceTap:
    """Ground truth tap that records every node enqueue/start/end and interrupt/decision.
    
    Bypasses display/sequencer entirely to provide deterministic proof of what actually ran.
    Uses unified logging system when enabled via ENABLE_TRACE_TAP environment variable.
    """
    
    def __init__(self, path="data/debug/ground_truth.jsonl"):
        self.path = path
        self.seq = 0
        self.lock = threading.Lock()
        self.events: List[Dict[str, Any]] = []
        
        # Check if trace tap is enabled via unified config
        self._enabled = self._check_enabled()
        self._logger = None
        
        if self._enabled:
            self._logger = self._init_logging()
            if self._logger:
                print(f"[TRACE_TAP] Unified logging enabled, events will go to unified logger")
            else:
                print(f"[TRACE_TAP] Unified logging not available, falling back to file-only mode")
                self._enabled = False
        
        # Ensure debug directory exists
        import os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        if not self._enabled:
            print(f"[TRACE_TAP] Trace tap disabled. Set ENABLE_TRACE_TAP=true to enable")

    def _check_enabled(self) -> bool:
        """Check if trace tap is enabled via unified config."""
        try:
            from core.tools.logging.config.config import UnifiedLoggingConfig
            config = UnifiedLoggingConfig.from_env()
            return config.sinks.get("trace_tap", {}).enabled
        except Exception:
            # Fall back to environment variable directly
            import os
            return os.getenv("ENABLE_TRACE_TAP", "false").lower() == "true"

    def _init_logging(self):
        """Initialize the unified logging system."""
        try:
            # First try to ensure logging bootstrap
            from core.tools.logging.utils.bootstrap_utils import ensure_logging_bootstrap
            ensure_logging_bootstrap()
            
            # Now try to get the logger
            from core.tools.logging.core.manager import get_logger
            return get_logger()
        except Exception as e:
            print(f"[TRACE_TAP] Failed to initialize unified logging: {e}")
            return None

    def _now(self) -> float:
        """Get monotonic seconds since epoch."""
        return time.perf_counter()

    def _emit(self, kind: str, **data):
        """Record an event with sequence number and timestamp."""
        with self.lock:
            self.seq += 1
            evt = {
                "seq": self.seq, 
                "t": self._now(), 
                "kind": kind, 
                **data
            }
            self.events.append(evt)
            
            # Use unified logging system if enabled
            if self._enabled and self._logger:
                try:
                    self._logger.emit("trace_tap", **evt)
                except Exception as e:
                    print(f"[TRACE_TAP ERROR] Failed to emit via unified logger: {e}")
                    # Fall back to file writing
                    self._write_to_file(evt)
            else:
                # Fall back to file writing when unified logging is disabled
                self._write_to_file(evt)

    def _write_to_file(self, evt: Dict[str, Any]):
        """Write event to JSONL file."""
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(evt, default=str) + "\n")
        except Exception as e:
            print(f"[TRACE_TAP ERROR] Failed to write to {self.path}: {e}")

    # Scheduler hooks (call these where you enqueue/execute)
    def on_enqueue(self, node: str, reason: str, edge: str, state_hash: str):
        """Record when a node is enqueued for execution."""
        self._emit("enqueue", 
                   node=node, 
                   reason=reason, 
                   edge=edge, 
                   state=state_hash, 
                   id=str(uuid.uuid4()))

    def on_node_start(self, node: str, run_id: str):
        """Record when a node starts executing."""
        self._emit("node_start", node=node, run_id=run_id)

    def on_node_end(self, node: str, run_id: str, ok: bool, summary: str = ""):
        """Record when a node finishes executing."""
        self._emit("node_end", 
                   node=node, 
                   run_id=run_id, 
                   ok=ok, 
                   summary=summary)

    # HITL hooks
    def on_interrupt(self, node: str, payload: Dict[str, Any]):
        """Record when HITL interrupt is detected."""
        self._emit("interrupt", 
                   node=node, 
                   payload=payload)

    def on_decision(self, node: str, decision: Dict[str, Any]):
        """Record when user makes HITL decision."""
        self._emit("decision", 
                   node=node, 
                   decision=decision)

    # Policy hooks
    def on_policy(self, node: str, decision: Dict[str, Any]):
        """Record when policy evaluation makes a decision."""
        self._emit("policy", 
                   node=node, 
                   decision=decision)

    # Scheduler state probe
    def on_scheduler_probe(self, thread_id: str, pending_nodes: List[str], snapshot_meta: Dict[str, Any]):
        """Record scheduler state snapshot."""
        self._emit("probe", 
                   thread_id=thread_id,
                   pending_nodes=pending_nodes,
                   snapshot_meta=snapshot_meta)

    def get_events(self) -> List[Dict[str, Any]]:
        """Get all recorded events (for analysis)."""
        with self.lock:
            return self.events.copy()

    def clear(self):
        """Clear in-memory events (keeps file)."""
        with self.lock:
            self.events.clear()
            self.seq = 0

    def is_enabled(self) -> bool:
        """Check if trace tap is currently enabled."""
        return self._enabled
