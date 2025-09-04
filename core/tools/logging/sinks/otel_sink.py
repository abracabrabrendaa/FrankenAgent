"""
OpenTelemetry sink for observability

Provides OpenTelemetry integration for tracing and metrics.
"""

from typing import Dict, Any
from core.tools.logging.core.base import BaseSink

class OTELSink(BaseSink):
    """OpenTelemetry integration"""
    def __init__(self):
        try:
            from opentelemetry import trace, metrics
            self.tracer = trace.get_tracer("agno-mvp")
            self.meter = metrics.get_meter("agno-mvp")
            self.enabled = True
        except ImportError:
            self.enabled = False
            
    def handle(self, event: Dict[str, Any]):
        if not self.enabled:
            return
            
        event_type = event["type"]
        
        # Create spans for significant events
        if event_type in ["workflow_start", "workflow_end", "node_start", "node_end"]:
            with self.tracer.start_as_current_span(f"agno.{event_type}") as span:
                span.set_attribute("event.type", event_type)
                for key, value in event.items():
                    if key != "type":
                        span.set_attribute(f"event.{key}", str(value))
        
        # Record metrics for performance events
        if event_type == "agent_run":
            duration_ms = event.get("duration_ms", 0)
            tokens = event.get("tokens_prompt", 0) + event.get("tokens_completion", 0)
            cost = event.get("cost_estimate", 0.0)
            
            # Record histograms
            self.meter.create_histogram("agent.duration_ms").record(duration_ms)
            self.meter.create_histogram("agent.tokens").record(tokens)
            self.meter.create_histogram("agent.cost").record(cost) 