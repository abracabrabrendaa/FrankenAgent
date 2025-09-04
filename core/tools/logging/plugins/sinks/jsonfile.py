# core/tools/logging/sinks/json_file_sink_plugin.py
### I need to set a file path for the json file sink###
import os
from core.tools.logging.plugins.base import BaseSinkPlugin
from core.tools.logging.sinks.json_file_sink import EnhancedJsonFileSink

_REGISTERED_PATHS: set[str] = set()


class JsonFileSinkPlugin(BaseSinkPlugin):
    @staticmethod
    def register(logger, config):
        path = config.get("path", "data/logs/all_events.jsonl")
        wanted = os.path.abspath(path)

        # Process-level guard against duplicate registrations
        if wanted in _REGISTERED_PATHS:
            return

        # Robust de-dupe: inspect sink_manager.sinks and unwrap wrappers
        sink_manager = getattr(logger, "sink_manager", None)
        if sink_manager and hasattr(sink_manager, "sinks"):
            for s in sink_manager.sinks:
                target = getattr(s, "sink", s)  # unwrap CircuitBreakerWrapper if present
                existing_path = None
                if isinstance(target, EnhancedJsonFileSink):
                    existing_path = getattr(target, "file_path", None)
                else:
                    # Best-effort: some custom sinks may expose 'file_path' differently
                    existing_path = getattr(target, "path", None) or getattr(target, "_path", None)
                if existing_path and os.path.abspath(str(existing_path)) == wanted:
                    return  # already registered for this path

        sink = EnhancedJsonFileSink(
            file_path=path,
            max_bytes=config.get("rotation", {}).get("max_bytes", 100_000_000),
            backup_count=config.get("rotation", {}).get("backup_count", 7),
            buffer_size=config.get("buffer_size", int(os.getenv("LOG_BUFFER_SIZE", "10"))),  # Allow env var override
            flush_interval=config.get("flush_interval", 1.0),
            metrics_registry=getattr(logger, "metrics_registry", None),
        )
        logger.register_sink(sink, priority=20, is_sync=True)
        _REGISTERED_PATHS.add(wanted)

    @staticmethod
    def is_available() -> bool:
        return True

def register(logger, config):
    JsonFileSinkPlugin.register(logger, config)

# Test utilities
def reset_for_tests():
    _REGISTERED_PATHS.clear()
