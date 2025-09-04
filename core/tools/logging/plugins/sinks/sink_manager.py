"""
Sink Manager for the unified logging system

Manages sink registration, dispatch, and circuit-breaker protection.
"""

import logging
from typing import Any, Dict, List
from dataclasses import dataclass
from core.tools.logging.config.config import UnifiedLoggingConfig, SinkConfig
from core.tools.logging.core.base import BaseSink
from core.tools.logging.sinks.circuit_breaker import CircuitBreakerWrapper
from core.tools.logging.utils.compact import compact

@dataclass
class SinkRegistration:
    """Registration information for a sink with priority and sync/async behavior"""
    sink: BaseSink
    priority: int  # Lower priority = earlier execution
    is_sync: bool  # Whether sink.handle() is fast and can run inline
    config: SinkConfig

class SinkManager:
    """Manages sink registration, dispatch, and circuit-breaker protection."""

    def __init__(self, config: UnifiedLoggingConfig):
        self.config = config
        self.sinks: List[BaseSink] = []
        self._registered_sinks: List[SinkRegistration] = []

    def register_sink(
        self,
        sink: BaseSink,
        priority: int = 100,
        is_sync: bool = False,
        enable_circuit_breaker: bool = True
    ):
        """Register a sink, wrapping it if desired for resilience."""
        # Check if we should wrap with DisplayTapSink
        import os
        if (os.getenv("LOG_DISPLAY_TAP", "false").lower() == "true" and 
            "display" in sink.__class__.__name__.lower()):
            from core.tools.logging.sinks.display_tap_sink import DisplayTapSink
            sink = DisplayTapSink(sink)
            
        if enable_circuit_breaker:
            sink = CircuitBreakerWrapper(sink)
        self.sinks.append(sink)
        
        # Get sink config from unified config
        sink_name = sink.__class__.__name__.lower().replace('sink', '')
        sink_config = self.config.sinks.get(sink_name, SinkConfig())
        
        # Create registration with priority and sync behavior
        registration = SinkRegistration(sink=sink, priority=priority, is_sync=is_sync, config=sink_config)
        self._registered_sinks.append(registration)
        
        # Sort by priority (lower = earlier)
        self._registered_sinks.sort(key=lambda s: s.priority)
        
        # Diagnostic logging for sink registration
        import logging
        logging.getLogger("app").info(
            f"Registered sink: {sink.__class__.__name__} "
            f"(priority={priority}, is_sync={is_sync}, "
            f"wrapped={sink.__class__.__name__ != sink.__class__.__name__})"
        )

    def dispatch(self, event: Dict[str, Any]):
        """
        Send the event to every registered sink.
        Failures in one sink are logged but do not stop delivery to others.
        """
        # Process sync sinks first (in priority order)
        for sink_reg in self._registered_sinks:
            if sink_reg.is_sync:
                try:
                    # Apply filter if configured
                    if sink_reg.config.filter:
                        key, val = next(iter(sink_reg.config.filter.items()))
                        if event.get(key) != val:
                            continue
                    
                    # Split paths: raw for display; compact for text/file sinks
                    ev = event
                    if not getattr(sink_reg.sink, "expects_raw", False):
                        ev = self._compact_event_for_logs(event)
                    
                    sink_reg.sink.handle(ev)
                except Exception as e:
                    logging.error(
                        f"Sync sink {sink_reg.sink.__class__.__name__} failed on event {event.get('type')}: {e}"
                    )
        
        # Then process async sinks (in priority order)
        for sink_reg in self._registered_sinks:
            if not sink_reg.is_sync:
                try:
                    # Apply filter if configured
                    if sink_reg.config.filter:
                        key, val = next(iter(sink_reg.config.filter.items()))
                        if event.get(key) != val:
                            continue
                    
                    # Split paths: raw for display; compact for text/file sinks
                    ev = event
                    if not getattr(sink_reg.sink, "expects_raw", False):
                        ev = self._compact_event_for_logs(event)
                    
                    # For async sinks, handle() may return a coroutine
                    maybe_coro = sink_reg.sink.handle(ev)
                    if hasattr(maybe_coro, "__await__"):
                        # This is a coroutine, but we're in sync context
                        # Log that it's async and continue
                        logging.debug(
                            f"Async sink {sink_reg.sink.__class__.__name__} returned coroutine for event {event.get('type')}"
                        )
                except Exception as e:
                    logging.error(
                        f"Async sink {sink_reg.sink.__class__.__name__} failed on event {event.get('type')}: {e}"
                    )

    def flush(self):
        """Call flush() on all registered sinks."""
        for sink_reg in self._registered_sinks:
            sink_reg.sink.flush()

    def _compact_event_for_logs(self, ev: dict) -> dict:
        """Shallow copy + targeted compaction of heavy fields"""
        # Skip compaction entirely for agent_output and tool events to preserve full content
        if ev.get("type") in ["agent_output", "tool_execution", "tool_start", "tool_end"]:
            return ev  # Return uncompacted event
        
        # Also skip compaction for node_end events that contain tool outputs
        if ev.get("type") == "node_end" and ev.get("result", {}).get("outputs"):
            return ev  # Return uncompacted event for tool node results
        
        out = dict(ev)
        heavy_fields = ("inputs","result","output","final_state","context","payload")
        for k in heavy_fields:
            if k in out and out[k] is not None:
                # Stronger depth for final_state; default elsewhere
                depth = 1 if (ev.get("type")=="workflow_end" and k=="final_state") else 2
                out[k] = compact(out[k], depth)
        return out 