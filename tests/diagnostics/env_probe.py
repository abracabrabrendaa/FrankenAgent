# diagnostics/env_probe.py
import os, logging, pathlib, json
from core.tools.logging.core.manager import get_logger

def log_env_and_logging_snapshot(where: str = "workflow_start"):
    """Probe what environment variables and logging configuration the workflow actually sees"""
    logger = get_logger()

    # visible env (limit to logging keys)
    keys = [
        "LOG_SCHEMA_VALIDATION", "LOG_LEVEL", "LOG_CONSOLE",
        "LOG_FILE", "LOG_FILE_PATH", "LOG_JSON_PATH",
        "ENABLE_OTEL", "ENABLE_METRICS", 
        "ENV_PROBE_DEBUG"
    ]
    env_view = {k: os.environ.get(k) for k in keys}

    # attached sinks (class names + any configured path we can detect)
    sinks = []
    for s, s_cfg in getattr(logger.sink_manager, "_registered_sinks", []):
        item = {"class": s.__class__.__name__}
        # try to expose the file path if available
        path = getattr(getattr(s, "sink", s), "file_path", None) or \
               (s_cfg.get("path") if isinstance(s_cfg, dict) else None)
        if path: item["path"] = str(path)
        
        # Add more sink details
        if hasattr(s, 'sink'):
            wrapped = s.sink
            item["wrapped_class"] = wrapped.__class__.__name__
            if hasattr(wrapped, 'file_path'):
                item["wrapped_path"] = str(wrapped.file_path)
            if hasattr(wrapped, 'file'):
                item["has_file_handle"] = wrapped.file is not None
        
        sinks.append(item)

    # Get logger configuration details
    logger_config = {
        "sink_count": len(logger.sink_manager.sinks) if hasattr(logger, 'sink_manager') else 0,
        "registered_sinks_count": len(getattr(logger.sink_manager, "_registered_sinks", [])),
        "pid": os.getpid(),
    }

    # Log the diagnostic information
    print(f"🔍 LOGGING ENVIRONMENT SNAPSHOT at {where}:")
    print(f"   Environment variables: {json.dumps(env_view, indent=2)}")
    print(f"   Logger config: {json.dumps(logger_config, indent=2)}")
    print(f"   Attached sinks: {json.dumps(sinks, indent=2)}")
    print(f"   Process ID: {os.getpid()}")
    print("---")

    return {
        "where": where,
        "env": env_view,
        "logger_config": logger_config,
        "sinks": sinks,
        "pid": os.getpid(),
    }
