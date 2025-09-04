"""
Unified LoggingManager for the consolidated logging system

Provides a single API for event emission with Pydantic validation, structured logging,
and circuit breaker protection for sinks. Replaces dual logging paths.
"""

import structlog
import logging
import sys
import os
from datetime import datetime, timezone
from typing import Union
from pyee import EventEmitter
from uuid import uuid4

from core.tools.logging.config.config import UnifiedLoggingConfig
from core.tools.logging.config.event_definitions import EVENT_SCHEMAS
from core.tools.logging.schemas.models import BaseEvent
from core.tools.logging.plugins.sinks.sink_manager import SinkManager

# Configure structlog to integrate with standard Python logging
# Note: Context processors will be configured by configure_context_processors()
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

# Import BaseSink and BaseListener from the base module
from core.tools.logging.core.base import BaseSink, BaseListener

class LoggingManager:
    """Unified logging manager with Pydantic validation and structured logging"""
    
    def __init__(self):
        # Load unified configuration
        self.config = UnifiedLoggingConfig.from_env()
        
        # Configure context processors for automatic context injection
        from core.tools.logging.utils.context_processors import configure_context_processors
        configure_context_processors()
        
        # Use structlog that integrates with standard Python logging
        self.logger = structlog.get_logger("app")
        # Get the app logger for standard logging messages
        self.app_logger = logging.getLogger("app")
        self.event_bus = EventEmitter()
        
        # Add bus ID for diagnostic purposes
        self.bus_id = f"bus:{uuid4().hex[:8]}"
        
        self.sink_manager = SinkManager(self.config)
        
        # Depth tracking for workflow nesting
        self._depth = 0

        # Track run_id for each nested workflow (stack aligned with depth)
        self._run_id_stack: list[str] = []
        
        # Don't auto-register plugins here - that will be done separately
        # to avoid circular imports during initialization
        self._initialized = True
        
    def _register_plugins(self):
        """Register all enabled plugins - called after initialization to avoid circular imports"""
        from core.tools.logging.plugins.plugin_registry import LoggingPluginRegistry
        registry = LoggingPluginRegistry(self.config)
        registry.register_enabled_plugins(self)
        
    def register_sink(self, sink: BaseSink, priority: int = 100, is_sync: bool = False, enable_circuit_breaker: bool = True):
        """Proxy to SinkManager (for backward compatibility)"""
        self.sink_manager.register_sink(sink, priority, is_sync, enable_circuit_breaker)
    
    def register_listener(self, listener: BaseListener):
        """Register a logging listener"""
        if not hasattr(self, '_listeners'):
            self._listeners = []
        self._listeners.append(listener)
    
    def register_tap_sink(self):
        """Register diagnostic tap sink to record all events"""
        class TapSink:
            def __init__(self):
                self.seen = []
        
        self._tap_sink = TapSink()
        print(f"[DIAGNOSTIC] Tap sink registered on bus {self.bus_id}")
    
    def print_tap_diagnostics(self):
        """Print tap sink diagnostics"""
        if hasattr(self, '_tap_sink'):
            print(f"\n[DIAGNOSTIC] Tap sink on bus {self.bus_id} recorded {len(self._tap_sink.seen)} events:")
            for event_type, bus_id in self._tap_sink.seen:
                print(f"  - {event_type} (bus: {bus_id})")
        else:
            print("[DIAGNOSTIC] No tap sink registered")
    
    def _get_event_log_level(self, event_type: str) -> str:
        """Get the log level for an event type from configuration"""
        if not hasattr(self, '_event_log_levels'):
            # Load event log levels from config file
            import json
            import os
            config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'event_log_levels.json')
            try:
                with open(config_path, 'r') as f:
                    self._event_log_levels = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                # Fallback to default mapping
                self._event_log_levels = {
                    "workflow_start": "INFO",
                    "workflow_end": "INFO", 
                    "node_start": "DEBUG",
                    "node_end": "DEBUG",
                    "agent_start": "DEBUG",
                    "agent_completion": "DEBUG",
                    "debug": "DEBUG",
                    "agent_run": "INFO",
                    "agent_output": "INFO",
                    "agent_result": "INFO",
                    "agent_selected": "INFO",
                    "workflow_summary": "INFO",
                    "collaboration_start": "INFO",
                    "collaboration_completion": "INFO",
                    "hitl_request": "INFO",
                    "hitl_response": "INFO",
                    "hitl_prompt": "INFO",
                    "hitl_decision": "INFO",
                    "hitl_metrics": "INFO",
                    "qa_analysis": "INFO",
                    "refinement_cycle": "INFO",
                    "workflow_completion": "INFO",
                    "agent_refinement": "INFO",
                    "llm_response": "INFO",
                    "allocation": "INFO",
                    "error": "WARNING"
                }
        
        return self._event_log_levels.get(event_type, "INFO")
    
    def _should_emit_event(self, event_level: str, configured_level: str) -> bool:
        """Check if an event should be emitted based on log level filtering"""
        level_hierarchy = {
            "DEBUG": 0,
            "INFO": 1, 
            "WARNING": 2,
            "ERROR": 3,
            "CRITICAL": 4
        }
        
        event_level_num = level_hierarchy.get(event_level.upper(), 1)  # Default to INFO
        configured_level_num = level_hierarchy.get(configured_level.upper(), 0)  # Default to DEBUG
        
        return event_level_num >= configured_level_num
    
    def _get_current_config(self):
        """Get current configuration from environment variables"""
        return UnifiedLoggingConfig.from_env()
        
    def emit(self, event: Union[BaseEvent, str], **payload):
        """
        Unified event emission with Pydantic validation
        
        Args:
            event: Either a Pydantic event model or event type string
            **payload: Event data (for legacy string-based emission)
        """
        
        # Get current configuration from environment variables
        current_config = self._get_current_config()
        
        # Handle both Pydantic models and legacy string-based emission
        if isinstance(event, BaseEvent):
            # Pydantic model - validate at instantiation time
            event_type = event.event_type
            event_dict = event.model_dump()
        else:
            # Legacy string-based emission
            event_type = event
            event_dict = payload
            
            # 1) Check for unknown event types first
            if event_type not in EVENT_SCHEMAS:
                error_msg = f"Unknown event type: {event_type}"
                print(error_msg, file=sys.stderr)
                self.app_logger.info(error_msg)
                return
            
            # Legacy field mapping for backward compatibility (BEFORE schema validation)
            if event_type == "llm_response" and "agent" in event_dict and "agent_name" not in event_dict:
                event_dict["agent_name"] = event_dict.pop("agent")
            
            # 2) Schema validation BEFORE any normalization/defaults (only if enabled)
            if current_config.enable_schema_validation:
                # Import validation function
                from core.tools.logging.utils import schema_utils
                
                # Validate raw payload BEFORE applying defaults
                ok, errors = schema_utils.validate_event(event_type, event_dict)
                if not ok:
                    schema_utils.log_validation_failure(event_type, errors)
                    return  # important: do NOT dispatch invalid events
                
                # Only apply defaults if validation passed
                schema = EVENT_SCHEMAS.get(event_type, {})
                
                # Fill defaults
                for key, default in schema.get("defaults", {}).items():
                    event_dict.setdefault(key, default)
                
                # Add schema version
                event_dict["schema_version"] = schema.get("version", "1.0")
                
                # One-liner field validation for LLM responses - if this trips, producer isn't sending required fields
                # or using drifted names (prompt_tokens vs tokens_prompt)
                if event_type == "llm_response":
                    assert {"agent_name", "model", "status"} <= set(event_dict.keys()), f"Missing required fields for llm_response: {event_dict}"
            else:
                # Skip validation but still fill defaults for consistency
                schema = EVENT_SCHEMAS.get(event_type, {})
                for key, default in schema.get("defaults", {}).items():
                    event_dict.setdefault(key, default)
                event_dict["schema_version"] = schema.get("version", "1.0")
            
        # *** Always override kind to the real event_type ***
        event_dict["kind"] = event_type
        
        # Get event's appropriate log level from config
        event_level = self._get_event_log_level(event_type)
        
        # Check if event should be emitted based on configured log level
        if not self._should_emit_event(event_level, current_config.log_level):
            return  # Skip this event
            
        # 3) Create enhanced event for sinks
        enhanced_payload = {
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": event_level,  # Use event's appropriate level, not configured level
            "_bus_id": self.bus_id,  # Tag every event with bus ID for diagnostics
            **event_dict
        }
        
        # Add depth tracking and run_id for workflow nesting
        if event_type == "workflow_start":
            enhanced_payload["depth"] = self._depth
                        # Generate and push a new run_id for this workflow
            run_id = uuid4().hex
            self._run_id_stack.append(run_id)
            enhanced_payload["run_id"] = run_id
            self._depth += 1
        elif event_type == "workflow_end":
            # Guard: Check if this is actually a completed workflow or an interrupted one
            final_state = enhanced_payload.get("final_state", {})
            if isinstance(final_state, dict) and final_state.get("__interrupt__"):
                # Downgrade to pending and do NOT close the run
                enhanced_payload["event_type"] = "workflow_pending"
                enhanced_payload["kind"] = "workflow_pending"
                # Remove success/error fields that don't apply to pending
                enhanced_payload.pop("success", None)
                enhanced_payload.pop("error", None)
                # Update event_type for processing
                event_type = "workflow_pending"
            
            # Handle depth tracking for both workflow_end and workflow_pending
            if event_type in ["workflow_end", "workflow_pending"]:
                enhanced_payload["depth"] = self._depth - 1
                # Attach current run_id (if available) then pop
                if self._run_id_stack:
                    enhanced_payload["run_id"] = self._run_id_stack[-1]
                self._depth = max(0, self._depth - 1)
                if self._run_id_stack:
                    self._run_id_stack.pop()
        else:
            enhanced_payload["depth"] = self._depth
            # Propagate current run_id to all events during an active workflow
            if self._run_id_stack:
                enhanced_payload["run_id"] = self._run_id_stack[-1]
        
        # 4) Structured log via structlog (for console/OTEL)
        # This integrates with the standard Python logging system configured by configure_logger()
        # Note: structlog is configured to integrate with standard Python logging, so this single call
        # will appear in both console and file outputs via the standard logging system
        self.logger.bind(**enhanced_payload).info(event_type)
                
        # 5) Create event for sinks and dispatch to all registered sinks
        # Include "type" field that sinks expect
        event_for_sinks = {"type": event_type, **enhanced_payload}
        
        # Add depth tracking to event_for_sinks as well (use the same depth value)
        event_for_sinks["depth"] = enhanced_payload["depth"]
        
        # DIAGNOSTIC: Record event for tap sink analysis
        if hasattr(self, '_tap_sink'):
            self._tap_sink.seen.append((event_type, enhanced_payload.get("_bus_id")))
        
        # Pass raw event to sinks; sinks handle their own serialization needs
        self.sink_manager.dispatch(event_for_sinks)
        
        # 5.5) Dispatch to registered listeners (for derived events like env_probe)
        if hasattr(self, '_listeners'):
            for listener in self._listeners:
                try:
                    listener.handle(event_for_sinks)
                except Exception as e:
                    # Log listener errors but don't break the event flow
                    self.app_logger.warning(f"Listener {type(listener).__name__} failed: {e}")
                
        # 6) Emit to event bus for legacy handlers (ignore errors if no listeners)
        try:
            # Ensure event bus events also have bus ID
            event_for_bus = {**event_for_sinks, "_bus_id": self.bus_id}
            self.event_bus.emit(event_type, event_for_bus)
        except Exception:
            # Ignore event bus errors - they're not critical for logging
            pass
    
    def add_event_listener(self, event_type: str, handler):
        """Add event listener for legacy compatibility"""
        self.event_bus.on(event_type, handler)
    
    def remove_event_listener(self, event_type: str, handler):
        """Remove event listener"""
        self.event_bus.remove_listener(event_type, handler)
    
    # Standard logging method proxies for backward compatibility
    def debug(self, msg, *args, **kwargs):
        """Proxy debug calls to the standard logger"""
        return self.app_logger.debug(msg, *args, **kwargs)
    
    def info(self, msg, *args, **kwargs):
        """Proxy info calls to the standard logger"""
        return self.app_logger.info(msg, *args, **kwargs)
    
    def warning(self, msg, *args, **kwargs):
        """Proxy warning calls to the standard logger"""
        return self.app_logger.warning(msg, *args, **kwargs)
    
    def error(self, msg, *args, **kwargs):
        """Proxy error calls to the standard logger"""
        return self.app_logger.error(msg, *args, **kwargs)
    
    def critical(self, msg, *args, **kwargs):
        """Proxy critical calls to the standard logger"""
        return self.app_logger.critical(msg, *args, **kwargs)
    
    def __getattr__(self, name):
        """Delegate unknown attributes to the standard logger for full compatibility"""
        if hasattr(self.app_logger, name):
            return getattr(self.app_logger, name)
        raise AttributeError(f"{self.__class__.__name__!r} has no attribute {name!r}")

# Idempotent global bootstrap state
_GLOBAL = {"logger": None, "initialized": False}

# Keep existing name for backward compatibility
_singleton = None

# PID guard for bootstrap
_bootstrapped_pid = None

def ensure_bootstrapped():
    """Ensure logging is bootstrapped for current process"""
    global _bootstrapped_pid
    if _bootstrapped_pid != os.getpid():
        from core.tools.logging.core.bootstrap import bootstrap_logging
        bootstrap_logging()
        _bootstrapped_pid = os.getpid()

def refresh_logging_config_for_startup():
    """Refresh logging configuration from environment variables at startup"""
    # Clear any existing logger to force re-initialization
    global _GLOBAL, _singleton, _bootstrapped_pid
    _GLOBAL = {"logger": None, "initialized": False}
    _singleton = None
    _bootstrapped_pid = None

def init_logging():
    """Idempotent initialization of the logging system.

    If already initialized, returns the existing manager without re-registering sinks.
    """
    global _GLOBAL, _singleton

    if _GLOBAL["initialized"] and _GLOBAL["logger"] is not None:
        # Check if manager exists but has no sinks - force registration if needed
        lm = _GLOBAL["logger"]
        sm = getattr(lm, "sink_manager", None)
        sinks = getattr(sm, "sinks", []) if sm else []
        if not sinks and hasattr(lm, "_register_plugins"):
            lm._register_plugins()
        return lm

    # Clear existing root handlers once
    for h in logging.root.handlers[:]:
        logging.root.removeHandler(h)

    # Ensure singleton exists
    if _singleton is None:
        _singleton = LoggingManager()
        _singleton._register_plugins()

    _GLOBAL["logger"] = _singleton
    _GLOBAL["initialized"] = True
    return _GLOBAL["logger"]

def get_logger() -> LoggingManager:
    """Get the singleton logger instance with lazy initialization"""
    global _GLOBAL, _singleton
    if _GLOBAL["logger"] is not None:
        return _GLOBAL["logger"]
    if _singleton is None:
        _singleton = LoggingManager()
        # Plugins are registered by init_logging(), not here
    _GLOBAL["logger"] = _singleton
    _GLOBAL["initialized"] = True
    return _GLOBAL["logger"]

# Convenience functions for backward compatibility
def emit(event: Union[BaseEvent, str], **payload):
    """Convenience function for event emission"""
    return get_logger().emit(event, **payload)

def register_sink(sink: BaseSink, enable_circuit_breaker: bool = True):
    """Convenience function for sink registration"""
    return get_logger().register_sink(sink, enable_circuit_breaker)



# Note: Replay functionality moved to core/tools/logging/replay_logs.py
# for simpler, leaner implementation focused on Phase 1 requirements

# Smoke test
if __name__ == "__main__":
    print("Testing LoggingManager...")
    
    # Test Pydantic model emission
    try:
        from core.tools.logging.schemas.models import WorkflowStartEvent, AgentRunEvent
        
        workflow_event = WorkflowStartEvent(workflow_name="test_workflow")
        get_logger().emit(workflow_event)
        print("✓ Pydantic model emission works")
        
        agent_event = AgentRunEvent(agent_name="test_agent", success=True)
        get_logger().emit(agent_event)
        print("✓ Agent event emission works")
        
    except Exception as e:
        print(f"✗ Pydantic emission failed: {e}")
    
    # Test legacy string-based emission
    try:
        get_logger().emit("workflow_start", workflow_name="legacy_test", goal="Test legacy")
        get_logger().emit("agent_run", agent_name="legacy_agent", success=True)
        print("✓ Legacy string-based emission works")
        
    except Exception as e:
        print(f"✗ Legacy emission failed: {e}")
    
    # Test validation
    try:
        get_logger().emit("workflow_start")  # Missing required field
        print("✗ Should have failed validation")
    except Exception as e:
        print(f"✓ Validation caught error: {type(e).__name__}")
    
    print("LoggingManager smoke test complete") 