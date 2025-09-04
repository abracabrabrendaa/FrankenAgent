"""
Schema Utilities for Unified Logging
Defines canonical field names and provides validation for schema compliance.
"""

import time
import json
import logging
import sys
import importlib.resources as pkg
from typing import Dict, Any, List
from pydantic import ValidationError
from core.tools.logging.core.manager import get_logger
from core.tools.logging.config.config import UnifiedLoggingConfig

# Load canonical event schema from JSON
with pkg.files("core.config").joinpath("event_schema.json").open("r") as f:
    SCHEMA = json.load(f)

def log_validation_failure(event_type: str, errors) -> None:
    """
    Emit a consistent validation-failure record.
    Tests look for: 'Schema validation failed for <event_type>'
    """
    msg = f"Schema validation failed for {event_type}"
    
    # Enhanced error reporting with details
    if isinstance(errors, list) and errors:
        error_details = "; ".join(errors)
        msg += f": {error_details}"
    
    # Log to the same logger name that tests capture
    logging.getLogger("app").info(msg, extra={"validation_errors": errors})
    # Also surface to stderr for local runs (keeps older tests happy)
    print(msg, file=sys.stderr)

# TODO: delete after 2025-08-01 when all helpers migrated
LEGACY_FIELD_MAP = {
    # Agent-related
    "agent": "agent_name",
    "agent_name": "agent_name",  # Already canonical
    "name": "agent_name",
    # Token-related
    "tokens_used": "tokens_prompt",  # Split into prompt/completion
    "tokens": "tokens_prompt",  # Default to prompt
    "tokens_prompt": "tokens_prompt",  # Already canonical
    "tokens_completion": "tokens_completion",  # Already canonical
    # Cost-related
    "cost": "cost_estimate",
    "cost_estimate": "cost_estimate",  # Already canonical
    "estimated_cost": "cost_estimate",
    # Workflow-related
    "workflow": "workflow_name",
    "workflow_name": "workflow_name",  # Already canonical
    "workflow_id": "workflow_id",  # Already canonical
    # Status-related
    "status": "status",  # Already canonical
    "success": "success",  # Already canonical
    "result": "success",
    # Error-related
    "error": "error",  # Already canonical
    "error_message": "error_message",  # Already canonical
    "error_type": "error_type",  # Already canonical
    "exception": "error_message",
    # Model-related
    "model": "model",  # Already canonical
    "model_name": "model",
    # Time-related
    "duration": "duration_ms",
    "duration_ms": "duration_ms",  # Already canonical
    "time_ms": "duration_ms",
    # Content-related
    "input": "prompt",
    "prompt": "prompt",  # Already canonical
    "output": "output",  # Already canonical
    "response": "output",
    "content": "output",
    # Task-related
    "task": "task",  # Already canonical
    "task_name": "task",
    # Note: "operation" is used in error events, not mapped to "task"
    "operation": "operation"  # Keep as-is for error events
}

def map_legacy_fields(record: Dict[str, Any]) -> Dict[str, Any]:
    mapped_record = {}
    for key, value in record.items():
        canonical_key = LEGACY_FIELD_MAP.get(key, key)
        mapped_record[canonical_key] = value
    return mapped_record

def validate_event_schema(kind: str, payload: Dict[str, Any]) -> List[str]:
    errors = []
    # Unknown event types are now handled by LoggingManager.emit() before this function is called
    if kind not in SCHEMA:
        return errors  # Return empty errors list - unknown events handled upstream
    required_fields = set(SCHEMA[kind]["required"])
    optional_fields = set(SCHEMA[kind]["optional"])
    all_valid_fields = required_fields | optional_fields
    missing_fields = required_fields - set(payload.keys())
    if missing_fields:
        errors.append(f"Missing required fields for {kind}: {missing_fields}")
    
    # Auto-added fields that should always be allowed
    auto_fields = {"schema_version", "timestamp", "event_type"}
    
    # Special handling for debug events - allow arbitrary fields for flexibility
    if kind == "debug":
        # For debug events, only check required fields, allow any additional fields
        pass
    else:
        # For other events, check for unknown fields
        unknown_fields = set(payload.keys()) - all_valid_fields - auto_fields
        if unknown_fields:
            errors.append(f"Unknown fields for {kind}: {unknown_fields}")
    
    # Debug information for validation failures
    if errors:
        errors.append(f"Schema for {kind}: required={required_fields}, optional={optional_fields}")
        errors.append(f"Payload keys: {set(payload.keys())}")
    
    return errors

def validate_event(kind: str, payload: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate event data and return (is_valid, errors).
    Tests look for: 'Schema validation failed for <event_type>'
    
    Now includes strict type validation using Pydantic models.
    """
    # First do field presence validation (existing logic)
    field_errors = validate_event_schema(kind, payload)
    
    # Then do strict type validation using Pydantic models
    type_errors = []
    try:
        from core.tools.logging.schemas.models import EVENT_MODELS
        
        if kind in EVENT_MODELS:
            model_class = EVENT_MODELS[kind]
            # Create a copy of payload with kind field for Pydantic validation
            validation_payload = payload.copy()
            validation_payload["event_type"] = kind
            
            # This will raise ValidationError if types don't match
            model_class(**validation_payload)
        else:
            # For events without Pydantic models, skip type validation
            pass
            
    except ImportError:
        # If models module isn't available, skip type validation
        pass
    except ValidationError as e:
        # Pydantic validation failed - extract error details
        for error in e.errors():
            field = error.get('loc', ['unknown'])[0] if error.get('loc') else 'unknown'
            msg = error.get('msg', 'Invalid type')
            input_value = error.get('input', 'unknown')
            expected_type = error.get('type', 'unknown')
            
            # Enhanced error message with context
            error_msg = f"Field '{field}': {msg}"
            if input_value != 'unknown':
                error_msg += f" (got {type(input_value).__name__}: {repr(input_value)[:100]})"
            if expected_type != 'unknown':
                error_msg += f" (expected: {expected_type})"
                
            type_errors.append(error_msg)
    except Exception as e:
        # Other exceptions
        type_errors.append(f"Type validation failed: {str(e)}")
    
    # Combine all errors
    all_errors = field_errors + type_errors
    return len(all_errors) == 0, all_errors

def emit_validated(kind: str, **payload) -> None:
    mapped_payload = map_legacy_fields(payload)
    mapped_payload.setdefault("schema_version", 1)
    mapped_payload.setdefault("timestamp", time.time())
    # Always include 'kind' in the payload for validation
    mapped_payload["kind"] = kind
    # Use centralized config for schema validation
    config = UnifiedLoggingConfig.from_env()
    if config.enable_schema_validation:
        errors = validate_event_schema(kind, mapped_payload)
        if errors:
            error_msg = f"Schema validation failed for {kind}: " + "; ".join(errors)
            logger = get_logger()
            logger.emit("error", 
                 error_type="SchemaValidationError",
                 error_message=error_msg,
                 operation="emit_validated",
                 context={"kind": kind, "payload_keys": list(payload.keys())})
            raise ValueError(error_msg)
    # Remove 'kind' from mapped_payload before passing as kwargs
    mapped_payload.pop('kind', None)
    logger = get_logger()
    logger.emit(kind, **mapped_payload) 