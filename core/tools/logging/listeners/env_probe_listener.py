from __future__ import annotations
import os
import platform
from typing import Dict, Any, Iterable
from datetime import datetime
from core.tools.logging.core.base import BaseListener
from core.tools.logging.core.manager import get_logger
from core.tools.logging.utils.framework_rules import framework_rules

BOOL_VARS = {"LOG_CONSOLE", "ENABLE_OTEL", "ENABLE_METRICS", "ENV_PROBE_DEBUG"}

def _coerce(v):
    if v is None: return None
    lv = str(v).strip().lower()
    if lv in {"true","1","yes","y"}: return True
    if lv in {"false","0","no","n"}: return False
    return v

def _snapshot_env(keys: Iterable[str]) -> Dict[str, Any]:
    env = os.environ
    out = {k: (_coerce(env.get(k)) if k in BOOL_VARS else env.get(k)) for k in keys}
    out["PYTHON_VERSION"] = platform.python_version()
    return out

class EnvProbeListener(BaseListener):
    def __init__(self, *, enabled=True, probe_points: Iterable[str] = (),
                 env_keys: Iterable[str] = (
                     "LOG_SCHEMA_VALIDATION","LOG_LEVEL","LOG_CONSOLE",
                     "LOG_FILE","LOG_FILE_PATH","LOG_JSON_PATH",
                     "ENABLE_OTEL","ENABLE_METRICS","ENV_PROBE_DEBUG"
                 ),
                 sample_rate: float = 1.0,
                 attach_logger_state: bool = True,
                 attach_sink_status: bool = True):
        self.enabled = enabled
        self.probe_points = set(probe_points)
        self.env_keys = tuple(env_keys)
        self.sample_rate = max(min(sample_rate, 1.0), 1e-6)
        self.attach_logger_state = attach_logger_state
        self.attach_sink_status = attach_sink_status
        self._ctr = 0
        
        # Register diagnostic tap sink if ENV_PROBE_DEBUG is enabled
        if self.enabled and os.getenv("ENV_PROBE_DEBUG", "false").lower() in ("1", "true", "yes", "on"):
            try:
                logger = get_logger()
                if hasattr(logger, 'register_tap_sink'):
                    logger.register_tap_sink()
            except Exception:
                # Silently fail if tap sink registration fails
                pass

    def _sample(self) -> bool:
        if self.sample_rate >= 1.0: return True
        self._ctr += 1
        # For sample_rate = 0.5, we want every 2nd event (when counter % 2 == 0)
        # For sample_rate = 0.25, we want every 4th event (when counter % 4 == 0)
        return (self._ctr % int(1/self.sample_rate)) == 0

    def handle(self, event: Dict[str, Any]) -> None:
        if not self.enabled: return
        # prevent loops
        if event.get("kind") == "env_probe": return

        kind = event.get("kind")
        stage = event.get("stage") or event.get("probe_point")

        # Only probe on workflow boundary events OR explicit probe points
        trigger = (
            (stage and stage in self.probe_points) or
            (kind and framework_rules.is_workflow_boundary_event(event))
        )
        
        if not trigger:
            return

        # ✅ CONSUMER PATTERN: Preserve run_id BEFORE emitting env_probe
        # This ensures we don't lose the run_id when LoggingManager processes workflow_end
        run_id = event.get("run_id")
        thread_id = event.get("thread_id")
        execution_id = event.get("execution_id")
        
        payload: Dict[str, Any] = {
            "probe_point": stage or kind,
            "environment": _snapshot_env(self.env_keys),
            "pid": os.getpid(),
        }

        # Add logger state and sinks info
        payload["logger_state"] = self._get_logger_state()
        payload["sinks"] = self._get_sinks_info()

        # ✅ CONSUMER PATTERN: Preserve all relevant IDs from triggering event
        if run_id:
            payload["run_id"] = run_id
        if thread_id:
            payload["thread_id"] = thread_id
        if execution_id:
            payload["execution_id"] = execution_id
        
        # Emit derived event (must be a known kind or registered)
        get_logger().emit("env_probe", **payload)

    def _get_logger_state(self) -> Dict[str, Any]:
        """Get current logger state information"""
        try:
            logger = get_logger()
            if self.attach_logger_state:
                sm = logger.sink_manager
                return {
                    "log_level": getattr(logger.config, "log_level", None),
                    "schema_validation": getattr(logger.config, "enable_schema_validation", None),
                    "registered_sinks_count": len(getattr(sm, "_registered_sinks", [])),
                    "sink_count": len(getattr(sm, "sinks", [])),
                }
            return {}
        except Exception as e:
            return {"probe_error": str(e)}

    def _get_sinks_info(self) -> Dict[str, Any]:
        """Get current sink status information"""
        try:
            logger = get_logger()
            if self.attach_sink_status:
                attached = []
                for s in getattr(logger.sink_manager, "sinks", []):
                    inner = getattr(s, "sink", None)
                    wrapper = s if inner else None
                    tgt = inner or s
                    item = {
                        "class": type(tgt).__name__,
                        "wrapped_by": type(wrapper).__name__ if wrapper else None,
                        "enabled": getattr(tgt, "enabled", getattr(s, "enabled", None)),
                    }
                    path = getattr(tgt, "file_path", None) or getattr(tgt, "path", None)
                    if path: 
                        item["path"] = path
                    
                    # optional counters if available
                    stats = {
                        "received": getattr(tgt, "events_received", None),
                        "emitted": getattr(tgt, "events_emitted", None),
                        "last_emit_ts": getattr(tgt, "last_emit_ts", None),
                    }
                    
                    # normalize ts
                    if isinstance(stats.get("last_emit_ts"), (int, float)) and stats["last_emit_ts"] is not None:
                        stats["last_emit_ts"] = datetime.fromtimestamp(stats["last_emit_ts"]).isoformat()
                    item["stats"] = stats
                    
                    # circuit breaker health
                    if wrapper:
                        item["circuit_breaker"] = {
                            "open": getattr(wrapper, "is_open", lambda: None)(),
                            "failure_count": getattr(wrapper, "failure_count", None),
                            "disabled": getattr(wrapper, "disabled", None),
                            "last_error": (str(getattr(wrapper, "last_error", ""))[:300] or None),
                            "last_trip_ts": getattr(wrapper, "last_trip_ts", None),
                        }
                    attached.append(item)
                return {"attached": attached}
            return {}
        except Exception as e:
            return {"probe_error": str(e)}
