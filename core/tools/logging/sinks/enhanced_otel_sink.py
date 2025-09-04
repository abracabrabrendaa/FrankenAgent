"""
Enhanced OpenTelemetry Sink

Provides enhanced OpenTelemetry integration for distributed tracing and metrics
with framework-specific handling for LangGraph and AutoGen.
"""

from typing import Dict, Any, Callable
from opentelemetry import trace, metrics
from core.tools.logging.core.base import BaseSink

class EnhancedOTELSink(BaseSink):
    expects_raw = False  # OTEL sinks get compacted data for monitoring
    
    def __init__(self, config: Dict[str, Any]):
        try:
            # ❌ FAIL FAST if providers not ready
            if not trace.get_tracer_provider():
                raise RuntimeError("No TracerProvider available - OpenTelemetry not initialized")
            if not metrics.get_meter_provider():
                raise RuntimeError("No MeterProvider available - OpenTelemetry not initialized")
            
            self.tracer = trace.get_tracer("agno-mvp")
            self.meter = metrics.get_meter("agno-mvp")
            self.config = config
        except Exception as e:
            raise RuntimeError(f"Failed to initialize EnhancedOTELSink: {e}") from e
        
        # Configuration-driven settings
        self.create_spans_for_all = config.get("create_spans_for_all", True)
        self.span_denylist = config.get("span_denylist", set())
        self.metric_denylist = config.get("metric_denylist", set())
        
        # Dynamic metric handler registry - no hardcoded lists
        self.metric_handlers = self._build_metric_handlers()
        
        # Dynamic event handler registry - prefix-based routing
        self.event_handlers = self._build_event_handlers()
        
    def handle(self, event: Dict[str, Any]):
        event_type = event["type"]
        
        # Create spans for all events by default (configurable)
        if self._should_create_span(event_type):
            try:
                with self.tracer.start_as_current_span(f"agno.{event_type}") as span:
                    self._add_span_attributes(span, event)
                    self._record_metrics(event)
            except Exception as e:
                # Log errors but don't crash the application
                import logging
                logging.error(f"Error creating span for {event_type}: {e}")
        
        # Dynamic event routing based on prefixes
        self._route_event_to_handlers(event)
    
    def _should_create_span(self, event_type: str) -> bool:
        """
        Determine if a span should be created for this event type.
        Configuration-driven: create spans for all events by default,
        with optional denylist for noisy events.
        """
        # ❌ FAIL-FAST: Check environment variable first
        import os
        if os.environ.get("ENABLE_ENHANCED_OTEL", "false").lower() != "true":
            return False
        
        if not self.create_spans_for_all:
            return False
        return event_type not in self.span_denylist
    
    def _add_span_attributes(self, span, event: Dict[str, Any]):
        """Add relevant attributes to the span dynamically"""
        for key, value in event.items():
            if key != "type" and value is not None:
                span.set_attribute(f"event.{key}", str(value))
    
    def _build_metric_handlers(self) -> Dict[str, Callable]:
        """Build metric handler registry dynamically"""
        return {
            "agent_run": self._record_agent_metrics,
            "workflow_end": self._record_workflow_metrics,
            "hitl_response": self._record_hitl_metrics,
            "qa_analysis": self._record_qa_metrics,
            "llm_response": self._record_llm_metrics,
            "error": self._record_error_metrics,
            "collaboration_completion": self._record_collaboration_metrics,
            # Add more handlers as needed - no hardcoded limits
        }
    
    def _build_event_handlers(self) -> Dict[str, Callable]:
        """Build event handler registry for specialized processing"""
        return {
            "langgraph_": self._handle_langgraph_event,
            "autogen_": self._handle_autogen_event,
            "hitl_": self._handle_hitl_event,
            "qa_": self._handle_qa_event,
            "llm_": self._handle_llm_event,
            "collaboration_": self._handle_collaboration_event,
            # Add more handlers as needed - no hardcoded limits
        }
    
    def _record_metrics(self, event: Dict[str, Any]):
        """Record metrics by dispatching to appropriate handler"""
        event_type = event["type"]
        
        # Skip if event is in metric denylist
        if event_type in self.metric_denylist:
            return
            
        handler = self.metric_handlers.get(event_type)
        if handler:
            handler(event)
    
    def _route_event_to_handlers(self, event: Dict[str, Any]):
        """Route event to specialized handlers based on prefixes"""
        event_type = event["type"]
        
        for prefix, handler in self.event_handlers.items():
            if event_type.startswith(prefix):
                handler(event)
                break  # Only one handler per event
    
    # Metric handlers - focused and single-purpose
    def _record_agent_metrics(self, event: Dict[str, Any]):
        """Record agent performance metrics"""
        duration_ms = event.get("duration_ms", 0)
        tokens = event.get("tokens_prompt", 0) + event.get("tokens_completion", 0)
        cost = event.get("cost_estimate", 0.0)
        success = event.get("success", True)
        
        self.meter.create_histogram("agent.duration_ms").record(duration_ms)
        self.meter.create_histogram("agent.tokens").record(tokens)
        self.meter.create_histogram("agent.cost").record(cost)
        self.meter.create_counter("agent.success_total").add(1 if success else 0)
        self.meter.create_counter("agent.failure_total").add(0 if success else 1)
    
    def _record_workflow_metrics(self, event: Dict[str, Any]):
        """Record workflow performance metrics"""
        success = event.get("success", True)
        duration_ms = event.get("duration_ms", 0)
        node_count = event.get("node_count", 0)
        
        self.meter.create_histogram("workflow.duration_ms").record(duration_ms)
        self.meter.create_histogram("workflow.node_count").record(node_count)
        self.meter.create_counter("workflow.success_total").add(1 if success else 0)
        self.meter.create_counter("workflow.failure_total").add(0 if success else 1)
    
    def _record_hitl_metrics(self, event: Dict[str, Any]):
        """Record HITL interaction metrics"""
        response_time_ms = event.get("response_time_ms", 0)
        decision = event.get("decision", "unknown")
        
        self.meter.create_counter("hitl.request_count").add(1)
        self.meter.create_histogram("hitl.response_time_ms").record(response_time_ms)
        self.meter.create_counter("hitl.approval_total").add(1 if decision == "approve" else 0)
    
    def _record_qa_metrics(self, event: Dict[str, Any]):
        """Record QA analysis metrics"""
        confidence = event.get("confidence", 0.0)
        verdict = event.get("qa_verdict", "unknown")
        refinement_count = event.get("refinement_count", 0)
        
        self.meter.create_histogram("qa.confidence_avg").record(confidence)
        self.meter.create_counter("qa.verdict_distribution").add(1, {"verdict": verdict})
        self.meter.create_histogram("qa.refinement_count").record(refinement_count)
    
    def _record_llm_metrics(self, event: Dict[str, Any]):
        """Record LLM response metrics"""
        response_time_ms = event.get("duration_ms", 0)
        token_usage = event.get("tokens_prompt", 0) + event.get("tokens_completion", 0)
        cost = event.get("cost_estimate", 0.0)
        
        self.meter.create_histogram("llm.response_time_ms").record(response_time_ms)
        self.meter.create_histogram("llm.token_usage").record(token_usage)
        self.meter.create_histogram("llm.cost_total").record(cost)
    
    def _record_error_metrics(self, event: Dict[str, Any]):
        """Record error metrics"""
        error_type = event.get("error_type", "unknown")
        event.get("error_message", "")
        
        self.meter.create_counter("error.count").add(1, {"error_type": error_type})
        self.meter.create_counter("error.rate").add(1)
    
    def _record_collaboration_metrics(self, event: Dict[str, Any]):
        """Record collaboration metrics"""
        success = event.get("success", True)
        agent_count = event.get("agent_count", 0)
        
        self.meter.create_counter("collaboration.success_total").add(1 if success else 0)
        self.meter.create_histogram("collaboration.agent_count").record(agent_count)
    
    # Event handlers - specialized processing
    def _handle_langgraph_event(self, event: Dict[str, Any]):
        """Handle LangGraph-specific events"""
        event_type = event["type"]
        
        if event_type == "langgraph_node_start":
            node_name = event.get("node_name", "unknown")
            with self.tracer.start_as_current_span(f"langgraph.node.{node_name}") as span:
                span.set_attribute("langgraph.node_name", node_name)
                span.set_attribute("langgraph.node_type", event.get("node_type", "unknown"))
                
        elif event_type == "langgraph_node_end":
            node_name = event.get("node_name", "unknown")
            success = event.get("success", True)
            duration_ms = event.get("duration_ms", 0)
            
            self.meter.create_histogram("langgraph.node.duration_ms").record(duration_ms)
            self.meter.create_counter("langgraph.node.success_total").add(1 if success else 0)
    
    def _handle_autogen_event(self, event: Dict[str, Any]):
        """Handle AutoGen-specific events"""
        event_type = event["type"]
        
        if event_type == "autogen_agent_start":
            agent_name = event.get("agent_name", "unknown")
            with self.tracer.start_as_current_span(f"autogen.agent.{agent_name}") as span:
                span.set_attribute("autogen.agent_name", agent_name)
                span.set_attribute("autogen.agent_type", event.get("agent_type", "unknown"))
                
        elif event_type == "autogen_agent_end":
            agent_name = event.get("agent_name", "unknown")
            success = event.get("success", True)
            duration_ms = event.get("duration_ms", 0)
            
            self.meter.create_histogram("autogen.agent.duration_ms").record(duration_ms)
            self.meter.create_counter("autogen.agent.success_total").add(1 if success else 0)
    
    def _handle_hitl_event(self, event: Dict[str, Any]):
        """Handle HITL-specific events with specialized span attributes"""
        event_type = event["type"]
        
        if event_type == "hitl_request":
            # Add HITL-specific span attributes
            pass
        elif event_type == "hitl_response":
            # Link HITL spans together
            pass
    
    def _handle_qa_event(self, event: Dict[str, Any]):
        """Handle QA & refinement events with specialized processing"""
        event_type = event["type"]
        
        if event_type == "qa_analysis":
            # Add QA-specific span attributes
            pass
        elif event_type == "refinement_cycle":
            # Track refinement cycles
            pass
    
    def _handle_llm_event(self, event: Dict[str, Any]):
        """Handle LLM tracking events with specialized processing"""
        event_type = event["type"]
        
        if event_type == "llm_response":
            # Add LLM-specific span attributes
            pass
        elif event_type == "allocation":
            # Track resource allocation
            pass
    
    def _handle_collaboration_event(self, event: Dict[str, Any]):
        """Handle collaboration events with specialized processing"""
        event_type = event["type"]
        
        if event_type == "collaboration_start":
            # Add collaboration-specific span attributes
            pass
        elif event_type == "agent_selected":
            # Track agent selection
            pass 