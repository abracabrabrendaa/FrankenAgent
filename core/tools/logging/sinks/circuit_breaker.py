"""
Circuit Breaker Wrapper for Sink Resilience

Provides circuit breaker protection for sinks to prevent cascading failures.
"""

import logging
from datetime import datetime
from typing import Dict, Any
from core.tools.logging.core.base import BaseSink

class CircuitBreakerWrapper(BaseSink):
    """Circuit-breaker wrapper around any BaseSink."""

    def __init__(self, sink: BaseSink, failure_threshold: int = 5):
        self.sink = sink
        self.failure_threshold = failure_threshold
        self.disabled = False
        self._alert_sent = False
        self._open = False
        self._fail_count = 0
        self._last_error = None
        self._last_trip_ts = None

    def is_open(self): 
        return self._open
    
    @property
    def failure_count(self): 
        return self._fail_count
    
    @property
    def last_error(self): 
        return self._last_error
    
    @property
    def last_trip_ts(self): 
        return self._last_trip_ts

    def handle(self, event: Dict[str, Any]):
        """Handle event with circuit breaker protection."""
        if self.disabled:
            return

        try:
            self.sink.handle(event)
            self._fail_count = 0  # Reset on success
            self._open = False
            self._alert_sent = False

        except Exception as e:
            self._fail_count += 1
            self._last_error = e
            if self._fail_count >= self.failure_threshold and not self._alert_sent:
                self.disabled = True
                self._open = True
                self._last_trip_ts = datetime.now().timestamp()
                self._alert_sent = True
                logging.error(
                    f"Sink {self.sink.__class__.__name__} disabled after "
                    f"{self._fail_count} failures: {e}"
                ) 