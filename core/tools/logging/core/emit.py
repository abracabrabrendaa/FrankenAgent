"""
Single emit façade for unified logging

All logging goes through this one function to ensure consistency
and eliminate duplicate write paths.
"""

import logging
import os
from datetime import datetime, timezone

# Configure the app logger
LOG = logging.getLogger("app")

def emit(kind: str, **payload) -> None:
    """
    Emit a structured event to the unified logging system.
    
    Args:
        kind: Event type (e.g., "agent_run", "workflow_start", "error")
        **payload: Event-specific data
    """
    # Optional schema validation (enabled via environment variable)
    if os.getenv("LOG_SCHEMA_VALIDATION", "false").lower() == "true":
        try:
            from core.tools.logging.utils.schema_utils import validate_event_schema, map_legacy_fields
            # Map legacy fields and validate schema
            mapped_payload = map_legacy_fields(payload)
            errors = validate_event_schema(kind, mapped_payload)
            if errors:
                # Log schema validation errors but don't fail the application
                error_msg = f"Schema validation failed for {kind}: {'; '.join(errors)}"
                LOG.warning(error_msg)
                # Also print to stderr for test compatibility
                import sys
                print(error_msg, file=sys.stderr)
                # Use mapped payload if validation fails (for backward compatibility)
                payload = mapped_payload
        except ImportError:
            # Schema utils not available, continue without validation
            pass
    # Always include 'kind' in the payload
    payload["kind"] = kind
    # Add schema version and timestamp to all events
    enhanced_payload = {
        "schema_version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **payload
    }
    # Log only the structured payload - no human-readable message needed
    LOG.info("", extra={"payload": enhanced_payload})

def get_app_logger() -> logging.Logger:
    """Get the configured app logger instance."""
    return LOG 