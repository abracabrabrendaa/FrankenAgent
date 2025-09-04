"""
Event definitions and schema management for unified logging system

Loads existing event schema from core/config/event_schema.json and provides
comprehensive defaults, versioning, and validation rules for all event types.
"""

import json
from pathlib import Path
from typing import Dict, Any, List

# Robust path resolution to core/config/event_schema.json from any working directory
def _find_schema_path() -> Path:
    """Find the event schema file from any working directory"""
    # Get the project root by finding the directory containing core/tools/logging
    current_file = Path(__file__)
    project_root = None
    
    # Walk up from current file location to find project root
    for parent in current_file.parents:
        if (parent / "core" / "tools" / "logging").exists():
            project_root = parent
            break
    
    if not project_root:
        # Fallback: try to find from current working directory
        cwd = Path.cwd()
        for parent in cwd.parents:
            if (parent / "core" / "tools" / "logging").exists():
                project_root = parent
                break
    
    if not project_root:
        raise FileNotFoundError(
            f"Could not determine project root. Current file: {current_file}, CWD: {Path.cwd()}"
        )
    
    schema_path = project_root / "core" / "config" / "event_schema.json"
    
    if not schema_path.exists():
        raise FileNotFoundError(
            f"Could not find event_schema.json at {schema_path}"
        )
    
    return schema_path

SCHEMA_PATH = _find_schema_path()

# Load raw schema
with open(SCHEMA_PATH) as f:
    RAW_SCHEMAS = json.load(f)

# Enhanced schema with defaults and versioning
EVENT_SCHEMAS: Dict[str, Dict[str, Any]] = {}

# Comprehensive defaults for all optional fields
DEFAULT_FIELDS = {
    # Timing and performance
    "duration_ms": 0,
    "load_time": 0,
    "response_time_ms": 0,
    
    # Success and error handling
    "success": True,
    "error": None,
    "error_type": None,
    "error_message": None,
    
    # Token and cost tracking
    "tokens_prompt": 0,
    "tokens_completion": 0,
    "tokens_prompt_est": 0,
    "cost_estimate": 0.0,
    
    # Workflow and node context
    "workflow_id": None,
    "node_count": 0,
    "inputs": {},
    "result": {},
    "final_state": {},
    "config": {},
    "context": {},
    
    # Agent and model information
    "model": None,
    "agent_name": None,
    "kind": "default",
    
    # HITL specific
    "request_id": None,
    "stage": None,
    "confidence_score": 0.0,
    "content_summary": "",
    "content_preview": "",
    "feedback": "",
    "feedback_preview": "",
    "decision": None,
    "metrics_data": {},
    
    # Collaboration specific
    "session_id": None,
    "turn_number": 0,
    "pattern_type": None,
    "agents": [],
    "max_turns": 0,
    "total_agents": 0,
    "final_turn": 0,
    "active_session": None,
    
    # QA and refinement
    "qa_verdict": None,
    "qa_reason": "",
    "refinement_target": "",
    "iteration": 0,
    "max_iterations": 0,
    "refinement_type": "",
    "qa_feedback": "",
    "original_output_length": 0,
    "refined_output_length": 0,
    "improvement_ratio": 0.0,
    "confidence": 0.0,
    "issues": [],
    "suggestions": [],
    "agent_spec_length": 0,
    "code_length": 0,
    "issue_count": 0,
    "suggestion_count": 0,
    
    # Output and content
    "output": "",
    "output_preview": "",
    "result_preview": "",
    "summary": {},
    "total_events": 0,
    "total_agents_generated": 0,
    "workflow_duration_ms": 0,
    
    # Lazy loading
    "component_name": "",
    "component_type": "",
    "cleaned_components": [],
    
    # Progress and messaging
    "message": "",
    "operation": "",
    "goal": "",
    "task": "",
    "status": "",
    "prompt": "",
    
    # Context and allocation
    "context_ratio": 0.0,
    "max_context": 0,
    "will_truncate": False,
    "details": {},
}

# Process each event type
for event_type, schema in RAW_SCHEMAS.items():
    EVENT_SCHEMAS[event_type] = {
        "version": "1.0",  # All events start at version 1.0
        "required": schema.get("required", []),
        "optional": schema.get("optional", []),
        "defaults": {
            # Only include defaults for fields that are actually optional in this event
            field: DEFAULT_FIELDS[field]
            for field in schema.get("optional", [])
            if field in DEFAULT_FIELDS
        }
    }

def get_event_schema(event_type: str) -> Dict[str, Any]:
    """Get the enhanced schema for an event type"""
    return EVENT_SCHEMAS.get(event_type, {})

def get_required_fields(event_type: str) -> List[str]:
    """Get required fields for an event type"""
    schema = get_event_schema(event_type)
    return schema.get("required", [])

def get_optional_fields(event_type: str) -> List[str]:
    """Get optional fields for an event type"""
    schema = get_event_schema(event_type)
    return schema.get("optional", [])

def get_defaults(event_type: str) -> Dict[str, Any]:
    """Get default values for an event type"""
    schema = get_event_schema(event_type)
    return schema.get("defaults", {})

def validate_event_data(event_type: str, data: Dict[str, Any]) -> List[str]:
    """Validate event data against schema, return list of missing required fields"""
    required_fields = get_required_fields(event_type)
    missing_fields = [field for field in required_fields if field not in data]
    return missing_fields

# Smoke test
if __name__ == "__main__":
    print(f"Loaded {len(EVENT_SCHEMAS)} event schemas from {SCHEMA_PATH}")
    print(f"Available event types: {list(EVENT_SCHEMAS.keys())}")
    
    # Test a few event types
    test_events = ["workflow_start", "agent_run", "node_start"]
    for event_type in test_events:
        schema = get_event_schema(event_type)
        print(f"\n{event_type}:")
        print(f"  Required: {schema.get('required', [])}")
        print(f"  Optional: {schema.get('optional', [])}")
        print(f"  Defaults: {list(schema.get('defaults', {}).keys())}") 