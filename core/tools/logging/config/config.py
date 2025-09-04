"""
Unified logger configuration for the consolidated logging system

Provides a single point of configuration for all logging handlers
with support for console output, JSONL files, and optional OpenTelemetry.
"""

import os
from pythonjsonlogger.json import JsonFormatter
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field



class EnhancedJsonFormatter(JsonFormatter):
    """Enhanced JSON formatter that properly handles extra fields and ensures level is included"""
    
    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        # Ensure level is always present
        log_record["level"] = record.levelname
        # Safely grab any `payload` that was shoved into record.extra
        payload = record.__dict__.get("payload")
        if isinstance(payload, dict):
            # Use payload timestamp if available
            ts = payload.get("timestamp")
            if ts:
                log_record["timestamp"] = ts
            log_record.update(payload)
        # Handle any other extra fields
        for key, value in record.__dict__.items():
            if key not in log_record and not key.startswith('_'):
                log_record[key] = value
        
        # Ensure timestamp is always a string
        if "timestamp" in log_record and not isinstance(log_record["timestamp"], str):
            # Convert float timestamp to ISO string if needed
            if isinstance(log_record["timestamp"], (int, float)):
                from datetime import datetime, timezone
                dt = datetime.fromtimestamp(log_record["timestamp"], tz=timezone.utc)
                log_record["timestamp"] = dt.isoformat()
            else:
                # For any other non-string type, convert to string
                log_record["timestamp"] = str(log_record["timestamp"])

 

# ============================================================================
# NEW PLUGIN-DRIVEN CONFIGURATION SYSTEM
# ============================================================================

class SinkConfig(BaseModel):
    """Configuration for a logging sink"""
    enabled: bool = Field(default=True, description="Whether sink is enabled")
    level: Optional[str] = Field(default=None, description="Log level for sink")
    config: Dict[str, Any] = Field(default_factory=dict, description="Sink-specific config")
    filter: Optional[Dict[str, Any]] = Field(default=None, description="Event filter (e.g., {'depth': 0} for root-only)")

class ListenerConfig(BaseModel):
    """Configuration for a logging listener"""
    enabled: bool = Field(default=True, description="Whether listener is enabled")
    auto_register: bool = Field(default=True, description="Auto-register on startup")
    config: Dict[str, Any] = Field(default_factory=dict, description="Listener-specific config")

class UnifiedLoggingConfig(BaseModel):
    """Unified configuration for all logging components"""
    version: str = Field(default="1.0", description="Configuration version")
    log_level: str = Field(default="DEBUG", description="Default log level")
    enable_schema_validation: bool = Field(default=True, description="Enable schema validation")
    policy_debug: bool = Field(default=False, description="Enable policy debug logging")
    
    # Sink configurations
    sinks: Dict[str, SinkConfig] = Field(
        default_factory=lambda: {
            "console_sink": SinkConfig(enabled=False),
            "jsonfile": SinkConfig(
                enabled=True, 
                config={"path": "data/logs/all_events.jsonl"},
                filter=None  # No filter - let tests handle filtering
            ),
            "display": SinkConfig(enabled=True),
            "otel": SinkConfig(enabled=False),  # Gets all events (no filter)
            "enhanced_otel": SinkConfig(
                enabled=False,  # Gets all events (no filter)
                config={
                    "endpoint": "http://localhost:4317",
                    "service_name": "agno-mvp",
                    "create_spans_for_all": True,
                    "span_denylist": set(),
                    "metric_denylist": set()
                }
            ),
            "metrics": SinkConfig(enabled=False),  # Gets all events (no filter)
            "context_injection": SinkConfig(enabled=False),  # Environment-gated context injection debugging
            "summary_sink": SinkConfig(enabled=True),  # Workflow summary generation
            "guardrails": SinkConfig(enabled=False),  # Moved to listeners
            "env_probe": SinkConfig(
                enabled=False,
                level=None,
                config={
                    "include_environment": True,
                    "include_logging_state": True,
                    "include_sink_status": True,
                    "redact_keys": ["OPENAI_API_KEY", "AZURE_", "AWS_SECRET", "TOKEN"],
                    "sample_rate": 1.0
                }
            ),
            "state_trace": SinkConfig(
                enabled=True,  # Always enabled when ENABLE_STATE_TRACE is true
                config={"trace_dir": "data/traces"}
            )
        }
    )
    
    # Listener configurations
    listeners: Dict[str, ListenerConfig] = Field(
        default_factory=lambda: {
            "token_tracker": ListenerConfig(enabled=True, auto_register=True),
            "guardrails": ListenerConfig(
                enabled=True,
                auto_register=True,
                config={
                    "rail_path": "config/guardrails/default.rail",
                    "mode": "fix"
                }
            ),
            "env_probe_listener": ListenerConfig(
                enabled=True,
                auto_register=True,
                config={
                    "sample_rate": 1.0,
                    "probe_points": [
                        "executor_init",
                        "workflow_execution_start",
                        "config_loaded",
                        "agent_loading_start",
                        "agent_loading_complete",
                        "agents_loaded",
                        "langgraph_workflow_start",
                        "plugin_setup_start",
                        "plugin_setup_complete",
                        "plugins_setup",
                        "graph_built",
                        "workflow_start_logging",
                        "workflow_start_logged",
                        "workflow_end_logging",
                        "workflow_end_logged"
                    ],
                    "attach_logger_state": True,
                    "attach_sink_status": True
                }
            )
        }
    )
    
    # Source tracking for configuration values
    source: Dict[str, str] = Field(default_factory=dict, description="Source of each configuration value")
    
    @classmethod
    def from_env(cls):
        """Create config from environment variables with source tracking"""
        cfg = cls.from_defaults()
        
        def pick(attr, env, cast=None):
            """Pick value from environment and track source"""
            val = os.getenv(env)
            if val is not None:
                if cast:
                    setattr(cfg, attr, cast(val))
                else:
                    setattr(cfg, attr, val)
                cfg.source[attr] = f"env:{env}"
            else:
                cfg.source.setdefault(attr, "default/config")
        
        # Pick values from environment with source tracking
        pick("log_level", "LOG_LEVEL")
        pick("enable_schema_validation", "LOG_SCHEMA_VALIDATION", lambda s: s.lower() == "true")
        
        # Handle sink configurations - update nested dicts directly
        if os.getenv("LOG_CONSOLE") is not None:
            cfg.sinks["console_sink"].enabled = os.getenv("LOG_CONSOLE", "false").lower() == "true"
            cfg.source["sinks.console_sink.enabled"] = "env:LOG_CONSOLE"
        
        if os.getenv("LOG_FILE") is not None:
            cfg.sinks["jsonfile"].enabled = os.getenv("LOG_FILE", "true").lower() == "true"
            cfg.source["sinks.jsonfile.enabled"] = "env:LOG_FILE"
        
        if os.getenv("LOG_FILE_PATH") is not None:
            cfg.sinks["jsonfile"].config["path"] = os.getenv("LOG_FILE_PATH")
            cfg.source["sinks.jsonfile.config.path"] = "env:LOG_FILE_PATH"
        
        if os.getenv("ENABLE_OTEL") is not None:
            cfg.sinks["otel"].enabled = os.getenv("ENABLE_OTEL", "false").lower() == "true"
            cfg.source["sinks.otel.enabled"] = "env:ENABLE_OTEL"
        
        if os.getenv("ENABLE_ENHANCED_OTEL") is not None:
            cfg.sinks["enhanced_otel"].enabled = os.getenv("ENABLE_ENHANCED_OTEL", "false").lower() == "true"
            cfg.source["sinks.enhanced_otel.enabled"] = "env:ENABLE_ENHANCED_OTEL"
        
        if os.getenv("OTEL_ENDPOINT") is not None:
            cfg.sinks["enhanced_otel"].config["endpoint"] = os.getenv("OTEL_ENDPOINT")
            cfg.source["sinks.enhanced_otel.config.endpoint"] = "env:OTEL_ENDPOINT"
        
        # State trace sink configuration
        if os.getenv("ENABLE_STATE_TRACE") is not None:
            cfg.sinks["state_trace"].enabled = os.getenv("ENABLE_STATE_TRACE", "false").lower() == "true"
            cfg.source["sinks.state_trace.enabled"] = "env:ENABLE_STATE_TRACE"
        
        if os.getenv("TRACE_DIR") is not None:
            cfg.sinks["state_trace"].config["trace_dir"] = os.getenv("TRACE_DIR")
            cfg.source["sinks.state_trace.config.trace_dir"] = "env:TRACE_DIR"
        
        if os.getenv("OTEL_SERVICE_NAME") is not None:
            cfg.sinks["enhanced_otel"].config["service_name"] = os.getenv("OTEL_SERVICE_NAME")
            cfg.source["sinks.enhanced_otel.config.service_name"] = "env:OTEL_SERVICE_NAME"
        
        if os.getenv("ENABLE_METRICS") is not None:
            cfg.sinks["metrics"].enabled = os.getenv("ENABLE_METRICS", "false").lower() == "true"
            cfg.source["sinks.metrics.enabled"] = "env:ENABLE_METRICS"
        
        if os.getenv("CONTEXT_INJECTION_DEBUG") is not None:
            cfg.sinks["context_injection"].enabled = os.getenv("CONTEXT_INJECTION_DEBUG", "false").lower() == "true"
            cfg.source["sinks.context_injection.enabled"] = "env:CONTEXT_INJECTION_DEBUG"
        
        if os.getenv("LOG_SUMMARY_SINK") is not None:
            cfg.sinks["summary_sink"].enabled = os.getenv("LOG_SUMMARY_SINK", "true").lower() == "true"
            cfg.source["sinks.summary_sink.enabled"] = "env:LOG_SUMMARY_SINK"
        
        if os.getenv("ENV_PROBE_DEBUG") is not None:
            cfg.sinks["env_probe"].enabled = os.getenv("ENV_PROBE_DEBUG", "false").lower() in ("1", "true", "yes", "on")
            cfg.source["sinks.env_probe.enabled"] = "env:ENV_PROBE_DEBUG"
            # Also enable the listener when the sink is enabled
            cfg.listeners["env_probe_listener"].enabled = cfg.sinks["env_probe"].enabled
            cfg.source["listeners.env_probe_listener.enabled"] = "env:ENV_PROBE_DEBUG"
        
        # optionally override sample rate: ENV_PROBE_SAMPLE=0.1
        sr = os.getenv("ENV_PROBE_SAMPLE")
        if sr:
            cfg.sinks["env_probe"].config["sample_rate"] = float(sr)
            cfg.source["sinks.env_probe.config.sample_rate"] = "env:ENV_PROBE_SAMPLE"
            # Also set the listener sample rate
            cfg.listeners["env_probe_listener"].config["sample_rate"] = float(sr)
            cfg.source["listeners.env_probe_listener.config.sample_rate"] = "env:ENV_PROBE_SAMPLE"
        
        # Handle listener configurations
        if os.getenv("ENABLE_GUARDRAILS") is not None:
            cfg.listeners["guardrails"].enabled = os.getenv("ENABLE_GUARDRAILS", "true").lower() == "true"
            cfg.source["listeners.guardrails.enabled"] = "env:ENABLE_GUARDRAILS"
        
        if os.getenv("GUARDRAILS_RAIL_PATH") is not None:
            cfg.listeners["guardrails"].config["rail_path"] = os.getenv("GUARDRAILS_RAIL_PATH")
            cfg.source["listeners.guardrails.config.rail_path"] = "env:GUARDRAILS_RAIL_PATH"
        
        if os.getenv("GUARDRAILS_MODE") is not None:
            cfg.listeners["guardrails"].config["mode"] = os.getenv("GUARDRAILS_MODE")
            cfg.source["listeners.guardrails.config.mode"] = "env:GUARDRAILS_MODE"
        
        # Handle policy debug configuration
        if os.getenv("POLICY_DEBUG") is not None:
            cfg.policy_debug = os.getenv("POLICY_DEBUG", "false").lower() in ("1", "true", "yes", "on")
            cfg.source["policy_debug"] = "env:POLICY_DEBUG"
        
        return cfg
    
    @classmethod
    def from_defaults(cls):
        """Create config with default values"""
        return cls()
    
    @classmethod
    def _migrate_config(cls, config_data: Dict[str, Any], from_version: str, to_version: str) -> Dict[str, Any]:
        """Migrate configuration between versions"""
        # Future migration logic here
        return config_data
    
    def should_load_plugin(self, plugin_name: str) -> bool:
        """Check if a plugin should be loaded based on configuration"""
        # Check sinks
        if plugin_name in self.sinks:
            return self.sinks[plugin_name].enabled
        
        # Check listeners
        if plugin_name in self.listeners:
            return self.listeners[plugin_name].enabled
        
        return False
    
    def get_plugin_config(self, plugin_name: str) -> Dict[str, Any]:
        """Get configuration for a specific plugin"""
        # Check sinks
        if plugin_name in self.sinks:
            return self.sinks[plugin_name].config
        
        # Check listeners
        if plugin_name in self.listeners:
            return self.listeners[plugin_name].config
        
        return {}

# Legacy compatibility function
def get_logger():
    """Get the unified logger instance for backward compatibility"""
    from core.tools.logging.core.manager import get_logger as get_manager_logger
    return get_manager_logger() 