"""
Display sink for registry-based rendering

Provides display output using registry renderers for different event types.
"""


import os
from typing import Dict, Any
from core.tools.logging.core.base import BaseSink
from core.display.sequencer import ThreadSequencer


class DisplaySink(BaseSink):
    """Display sink using registry renderers"""
    expects_raw = True  # Display needs full event data for rendering
    
    def __init__(self, max_queue_size: int = 1000, variant_pref=None):
        self._seen = 0
        self._dropped = 0
        self._last_error = None
        self.sequencer = ThreadSequencer(max_queue_size)
        self.variant_pref = variant_pref or ["console"]
        
        # Get display configuration for dispatch mode
        from core.display.config import get_display_config_manager
        self._config_manager = get_display_config_manager()
        
    def handle(self, event: Dict[str, Any]):
        try:
            self._seen += 1
            if os.getenv("DISPLAY_ASSERT", "false").lower() == "true":
                assert isinstance(event, dict), "DisplaySink expected dict event"
                # Adjust to your real schema
                assert "type" in event, f"Missing type in {list(event.keys())}"
                # If you filter by event_type set, check it explicitly:
                # assert event["type"] in self._allowlist, f"Filtered out: {event['type']}"
            
            event_type = event["type"]
        
               
            # UI/async path → sequencer with registry renderers
            from core.display.registry import get_renderer, get_ordering
            renderer = get_renderer(event_type, "default") or get_renderer("default", "default")
            
            if not renderer:
                return

            # Get thread_id for sequencer (LangGraph) OR session_id for Autogen
            thread_id = event.get("thread_id") or event.get("session_id") or event.get("run_id")
            
            if not thread_id:
                return

            # Get ordering from registry
            ordered = get_ordering(event_type)
            
            # UI/async path → sequencer
            ok = self.sequencer.enqueue(thread_id, event, renderer, ordered)
            if not ok:
                # Backpressure policy: log, drop, or raise
                # logging.warning("Display queue full for %s; dropping event %s", thread_id, event_type)
                pass
        except Exception as e:
            self._last_error = repr(e)
            raise
    
    