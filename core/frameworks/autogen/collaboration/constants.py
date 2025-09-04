"""
AutoGen compatibility constants.

This module consolidates all hardcoded constants used across the autogen system.
"""

# Streaming configuration
PUMP_INTERVAL_MS = 30
DEFAULT_INTERVAL_MS = 30

# Message defaults
DEFAULT_SOURCE = "system"
DEFAULT_UNKNOWN_SOURCE = "unknown"

# Status values
STATUS_RUNNING = "running"
STATUS_COMPLETED = "completed"
STATUS_TERMINATED = "terminated"

# Error messages
ERROR_NO_RESPONSE = "No response"
ERROR_COLLABORATION = "Collaboration error: {}"
ERROR_STREAMING_MANAGER = "StreamingManager not initialized on CollaborationManager"

# Workflow state keys
COLLABORATION_KEY = "_collaboration"
DISPLAY_KEY = "_display"
MESSAGES_KEY = "messages"
GOAL_KEY = "goal"
USER_REQUEST_KEY = "user_request"

# Metadata keys
IS_STREAM_CHUNK_KEY = "is_stream_chunk"
DELTA_KEY = "delta"
SENDER_KEY = "sender"

# Collaboration Pattern Types
PATTERN_TYPE_ROUND_ROBIN = "round_robin"
PATTERN_TYPE_SELECTOR = "selector"
PATTERN_TYPE_SWARM = "swarm"

# Default Values
DEFAULT_PATTERN_TYPE = PATTERN_TYPE_ROUND_ROBIN
DEFAULT_MAX_TURNS = 10
DEFAULT_MAX_SELECTOR_ATTEMPTS = 3
DEFAULT_START_INDEX = 0

# Validation Limits
MIN_MAX_TURNS = 1
MIN_MAX_SELECTOR_ATTEMPTS = 1
MAX_MAX_SELECTOR_ATTEMPTS = 10
MIN_START_INDEX = 0

# Pattern Names Mapping (for dynamic registry)
PATTERN_CLASS_TO_TYPE = {
    "RoundRobinPattern": PATTERN_TYPE_ROUND_ROBIN,
    "SelectorPattern": PATTERN_TYPE_SELECTOR,
    "SwarmPattern": PATTERN_TYPE_SWARM,
}

# Available Pattern Types List
AVAILABLE_PATTERN_TYPES = [
    PATTERN_TYPE_ROUND_ROBIN,
    PATTERN_TYPE_SELECTOR,
    PATTERN_TYPE_SWARM,
]
