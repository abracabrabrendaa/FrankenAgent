# core/tools/logging/plugins/sinks/trace_tap.py
"""
Trace Tap Sink Plugin

Writes trace_tap events directly to dedicated trace files,
independent of the main JSON sink configuration.
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime
from core.tools.logging.plugins.base import BaseSinkPlugin
from core.tools.logging.core.base import BaseSink


class TraceTapSink(BaseSink):
    """Dedicated sink for trace_tap events that writes to its own files."""
    
    def __init__(self, trace_dir: str = "data/debug"):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self._current_run_id = None
        
    def handle(self, event: dict):
        """Handle trace_tap events by writing to dedicated trace files."""
        event_type = event.get("event_type") or event.get("type")
        
        # Only handle trace_tap events
        if event_type != "trace_tap":
            return
            
        # Extract run ID and kind for file naming
        run_id = event.get("workflow_id") or event.get("session_id") or "unknown"
        kind = event.get("kind", "unknown")
        
        # Update current run ID
        if self._current_run_id != run_id:
            self._current_run_id = run_id
            
        # Create intuitive filename: trace_tap_{kind}_{date}_{short_run_id}.ndjson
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
        
        # Clean kind name for filename (remove special chars)
        clean_kind = "".join(c for c in kind if c.isalnum() or c in "_-")
        
        event_file = self.trace_dir / f"trace_tap_{clean_kind}_{date_str}_{short_run_id}.ndjson"
        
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


class TraceTapSinkPlugin(BaseSinkPlugin):
    @staticmethod
    def register(logger, config):
        """Register the trace tap sink."""
        trace_dir = config.get("path", "data/debug")
        
        # Check if already registered
        sink_manager = getattr(logger, "sink_manager", None)
        if sink_manager and hasattr(sink_manager, "sinks"):
            for s in sink_manager.sinks:
                if isinstance(s, TraceTapSink):
                    return  # Already registered
        
        sink = TraceTapSink(trace_dir=trace_dir)
        logger.register_sink(sink, priority=15, is_sync=True)  # Higher priority than JSON sink

    @staticmethod
    def is_available() -> bool:
        return True


def register(logger, config):
    TraceTapSinkPlugin.register(logger, config)
