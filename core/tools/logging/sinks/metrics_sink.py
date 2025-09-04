"""
Prometheus metrics sink for monitoring

Provides Prometheus metrics integration for monitoring and alerting.
"""

from typing import Dict, Any
from core.tools.logging.core.base import BaseSink

class MetricsSink(BaseSink):
    """Prometheus metrics integration"""
    def __init__(self):
        try:
            from prometheus_client import Counter, Histogram, Gauge
            self.enabled = True
            
            # Define metrics
            self.event_counter = Counter('agno_events_total', 'Total events by type', ['event_type'])
            self.workflow_duration = Histogram('agno_workflow_duration_seconds', 'Workflow duration')
            self.active_workflows = Gauge('agno_active_workflows', 'Active workflows')
            
        except ImportError:
            self.enabled = False
            
    def handle(self, event: Dict[str, Any]):
        if not self.enabled:
            return
            
        event_type = event["type"]
        
        # Increment event counter
        self.event_counter.labels(event_type=event_type).inc()
        
        # Record workflow metrics
        if event_type == "workflow_start":
            self.active_workflows.inc()
        elif event_type == "workflow_end":
            self.active_workflows.dec()
            duration_ms = event.get("duration_ms", 0)
            self.workflow_duration.observe(duration_ms / 1000.0) 