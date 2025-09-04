# core/tools/logging/plugins/sinks/state_trace.py
"""
State Tracing Sink Plugin

Writes state tracing events directly to dedicated trace files,
independent of the main JSON sink configuration.
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime
from core.tools.logging.plugins.base import BaseSinkPlugin
from core.tools.logging.core.base import BaseSink


class StateTraceSink(BaseSink):
    """Dedicated sink for state tracing events that writes to its own files."""
    
    def __init__(self, trace_dir: str = "data/traces"):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self._current_run_id = None
        
    def handle(self, event: dict):
        """Handle state tracing events by writing to dedicated trace files."""
        event_type = event.get("event_type") or event.get("type")
        
        # Handle state tracing events AND interrupt events
        if event_type not in ["state_mutation", "state_diff", "state_validation", "checkpoint_put", "checkpoint_get", "checkpoint_aget_tuple", "lg_interrupt", "interrupt"]:
            return
            
        # Extract run ID and key for file naming
        run_id = event.get("lg_run_id")
        
        # For interrupt events, we need to handle them differently
        if event_type in ["lg_interrupt", "interrupt"]:
            # Interrupt events don't have a "key" field, so we create a special trace file
            key = "__interrupt__"
        else:
            # Regular state tracing events
            key = event.get("key")
            
        if not run_id or not key:
            return
            
        # Check if we should trace this specific key (for state events only)
        if event_type not in ["lg_interrupt", "interrupt"]:
            trace_key_only = os.environ.get("TRACE_KEY_ONLY")
            if trace_key_only and key != trace_key_only:
                return  # Skip this key - not the one we want to trace
            
        # Update current run ID
        if self._current_run_id != run_id:
            self._current_run_id = run_id
            
        # Create intuitive filename: trace_{key}_{date}_{short_run_id}.ndjson
        timestamp = event.get("timestamp", time.time())
        if isinstance(timestamp, str):
            try:
                # Parse ISO timestamp string
                dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                timestamp = dt.timestamp()
            except:
                timestamp = time.time()
        
        date_str = datetime.fromtimestamp(timestamp).strftime("%Y%m%d")
        short_run_id = run_id[:10] if len(run_id) > 10 else run_id
        
        # Clean key name for filename (remove special chars)
        clean_key = "".join(c for c in key if c.isalnum() or c in "_-")
        
        event_file = self.trace_dir / f"trace_{clean_key}_{date_str}_{short_run_id}.ndjson"
        
        # Add timestamp if not present
        if "timestamp" not in event:
            event["timestamp"] = time.time()
            
        # Write event to file
        try:
            with open(event_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except Exception as e:
            # Silently fail to avoid breaking the main workflow
            pass


class StateTraceSinkPlugin(BaseSinkPlugin):
    @staticmethod
    def register(logger, config):
        """Register the state trace sink."""
        trace_dir = config.get("trace_dir", "data/traces")
        
        # Check if already registered
        sink_manager = getattr(logger, "sink_manager", None)
        if sink_manager and hasattr(sink_manager, "sinks"):
            for s in sink_manager.sinks:
                if isinstance(s, StateTraceSink):
                    return  # Already registered
        
        sink = StateTraceSink(trace_dir=trace_dir)
        logger.register_sink(sink, priority=15, is_sync=True)  # Higher priority than JSON sink

    @staticmethod
    def is_available() -> bool:
        return True


def register(logger, config):
    StateTraceSinkPlugin.register(logger, config)
