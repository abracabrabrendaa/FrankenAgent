# core/tools/logging/plugins/sinks/hitl_trace.py
"""
HITL Tracing Sink Plugin

Writes HITL events directly to dedicated trace files,
independent of the main JSON sink configuration.
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime
from core.tools.logging.plugins.base import BaseSinkPlugin
from core.tools.logging.core.base import BaseSink


class HITLTraceSink(BaseSink):
    """Dedicated sink for HITL events that writes to its own files."""
    
    def __init__(self, trace_dir: str = "data/hitl_traces"):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self._current_thread_id = None
        
    def handle(self, event: dict):
        """Handle HITL events by writing to dedicated trace files."""
        event_type = event.get("event_type") or event.get("type")
        
        # Only handle HITL-specific events
        if event_type not in ["hitl_interrupt", "hitl_decision"]:
            return
            
        # Extract thread ID for file naming
        thread_id = event.get("thread_id")
        
        if not thread_id:
            return
            
        # Update current thread ID
        if self._current_thread_id != thread_id:
            self._current_thread_id = thread_id
            
        # Create intuitive filename: hitl_trace_{date}_{short_thread_id}.ndjson
        # Consolidate by thread - all HITL events for one execution go in one file
        timestamp = event.get("timestamp", time.time())
        if isinstance(timestamp, str):
            try:
                # Parse ISO timestamp string
                dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                timestamp = dt.timestamp()
            except:
                timestamp = time.time()
        
        date_str = datetime.fromtimestamp(timestamp).strftime("%Y%m%d")
        short_thread_id = thread_id[:10] if len(thread_id) > 10 else thread_id
        
        event_file = self.trace_dir / f"hitl_trace_{date_str}_{short_thread_id}.ndjson"
        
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


class HITLTraceSinkPlugin(BaseSinkPlugin):
    @staticmethod
    def register(logger, config):
        """Register the HITL trace sink."""
        trace_dir = config.get("trace_dir", "data/hitl_traces")
        
        # Check if already registered
        sink_manager = getattr(logger, "sink_manager", None)
        if sink_manager and hasattr(sink_manager, "sinks"):
            for s in sink_manager.sinks:
                if isinstance(s, HITLTraceSink):
                    return  # Already registered
        
        sink = HITLTraceSink(trace_dir=trace_dir)
        logger.register_sink(sink, priority=15, is_sync=True)  # Higher priority than JSON sink

    @staticmethod
    def is_available() -> bool:
        return True


def register(logger, config):
    HITLTraceSinkPlugin.register(logger, config)
