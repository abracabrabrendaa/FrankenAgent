# Logging System Overview

**Last Updated**: 2025-08-27  
**Status**: Production Ready  
**Purpose**: Core documentation of the unified logging system - what it is, how it works, and how to use it

---

## What Is The Logging System?

The Unified Logging System is the **core event processing and distribution engine** that provides structured logging, event validation, and multi-destination routing across the platform. It's built on Pydantic models for type safety and integrates seamlessly with the display system.

### Core Design Principles

- **Unified API**: Single `emit()` method for all event types
- **Type Safety**: Pydantic models for compile-time validation
- **Structured Logging**: JSON output via structlog integration
- **Flexible Routing**: Priority-based sink execution
- **Backward Compatibility**: Legacy event handlers continue to work

---

## How It Works

### **Architecture Overview**

```
Events → LoggingManager → Validation → Context Injection → Sink Distribution → Multiple Destinations
```

### **Key Components**

#### **LoggingManager** - Central Coordinator
**Location**: `core/tools/logging/manager.py`

**Responsibilities**:
- Event validation (Pydantic models)
- Automatic context injection (workflow, agent, session)
- Event distribution to all registered sinks
- Event bus management

#### **SinkManager** - Event Routing Engine
**Location**: `core/tools/logging/sink_manager.py`

**Features**:
- Priority-based execution (lower = earlier)
- Sync/async sink handling
- Circuit breaker protection
- Event filtering per sink

#### **Event Models** - Type-Safe Definitions
**Location**: `core/tools/logging/models.py`

**Key Models**:
- `BaseEvent` - Common fields for all events
- `WorkflowStartEvent`, `WorkflowEndEvent` - Workflow lifecycle
- `NodeStartEvent`, `NodeEndEvent` - Node execution
- `AgentOutputEvent` - Agent results

### **Event Flow**

1. **Event Creation**: Pydantic model with type safety
2. **Validation**: Schema compliance and type checking
3. **Context Injection**: Workflow, agent, session context
4. **Sink Distribution**: Priority-based routing to all sinks
5. **Processing**: Sync sinks first, then async sinks

### **Available Sinks**

- **DisplaySink**: Routes to display system
- **JsonFileSink**: JSONL file logging with buffering
- **ConsoleSink**: Human-readable output
- **OTELSink**: OpenTelemetry integration
- **SummarySink**: Workflow summaries
- **MetricsSink**: Prometheus metrics

---

## State Tracing System

### **Overview**

The State Tracing System provides **deterministic, per-key state persistence and mutation tracking** for LangGraph workflows. It enables you to trace individual field changes across workflow execution with minimal infrastructure overhead.

### **How State Tracing Works**

#### **1. TracedState Proxy**
```python
from core.frameworks.langgraph.utils.state_trace import TracedState

# Wrap LangGraph state dict with tracing
state = TracedState({"initial": "value"}, run_id="workflow_123")

# All mutations are automatically logged
state["new_key"] = "new_value"      # Emits state_mutation event
del state["old_key"]                 # Emits state_mutation event
```

#### **2. Node-Level Decorator**
```python
from core.frameworks.langgraph.utils.state_trace import trace_node

@trace_node("designer_node")
def designer_agent(state: dict) -> dict:
    # State changes are automatically tracked
    state["agent_spec"] = "Design specification..."
    return state
```

#### **3. Automatic Event Emission**
Every state mutation automatically emits structured events:
- **`state_mutation`**: Per-key changes (set/del operations)
- **`state_diff`**: Node-level before/after differences  
- **`state_validation`**: Optional validation results

### **State Tracing Events**

#### **StateMutationEvent**
```json
{
  "type": "state_mutation",
  "lg_run_id": "workflow_123",
  "op": "set",
  "key": "agent_spec",
  "state_version": 5,
  "old_hash": "abc123",
  "new_hash": "def456",
  "old_type": "str",
  "new_type": "str"
}
```

#### **StateDiffEvent**
```json
{
  "type": "state_diff",
  "lg_run_id": "workflow_123",
  "keys_changed": "agent_spec,designer_metadata",
  "node_name": "designer_node",
  "state_version_before": 4,
  "state_version_after": 6
}
```

### **Usage Example**

```python
# Enable state tracing
os.environ["ENABLE_STATE_TRACE"] = "true"

# In your LangGraph workflow
from core.frameworks.langgraph.utils.state_trace import TracedState

# Wrap state with tracing
state = TracedState(initial_state, run_id=workflow_id)

# Use in nodes - mutations are automatically logged
@trace_node("my_node")
def my_node(state: dict) -> dict:
    state["result"] = "computed value"
    return state
```

---

## JSON File Sink Behavior

### **Buffering and Flushing**

The `EnhancedJsonFileSink` uses an intelligent buffering system to balance performance and reliability:

#### **Configuration**
```python
# Default settings
buffer_size: 10          # Events buffered until 10 collected
flush_interval: 1.0      # Automatic flush every 1 second
max_bytes: 100_000_000   # File rotation at ~100MB
backup_count: 7          # Keep 7 rotated files
```

#### **Flushing Behavior**

**Automatic Flushing**:
- **Buffer Full**: When 10 events accumulate
- **Time Interval**: Every 1 second
- **File Rotation**: When size limit reached

**Manual Flushing**:
```python
# Force immediate write
json_sink.flush()

# Useful for testing or critical events
logger.emit("critical_event", data="important")
json_sink.flush()  # Ensure immediate persistence
```

#### **Performance Benefits**

- **Reduced Disk I/O**: Batch writes instead of per-event writes
- **Better Throughput**: Handles high-volume event streams efficiently
- **Configurable**: Adjust buffer size and interval for your use case

#### **Monitoring Flush Status**

```python
# Check sink statistics
json_sink = logger.sink_manager.get_sink("jsonfile")
print(f"Write count: {json_sink.write_count}")
print(f"Error count: {json_sink.error_count}")
print(f"Last write: {json_sink.last_write_time}")
```

---

## How To Use It

### **Basic Event Emission**

#### **Event Emission with Pydantic Models**
```python
from core.tools.logging.core.manager import get_logger
from core.tools.logging.models import WorkflowStartEvent

# Get logger instance
logger = get_logger()

# Create and emit event
event = WorkflowStartEvent(
    workflow_name="agent_creation",
    goal="Create a new agent",
    node_count=5
)
logger.emit(event)  # Compile-time validation, automatic defaults
```

### **Debug Logging Patterns**

**⚠️ IMPORTANT: Use ONLY the first pattern for debug logging**

#### **✅ CORRECT: Direct Event Emission (USE THIS)**
```python
from core.tools.logging.core.manager import get_logger
logger = get_logger()

# Debug events - this is the ONLY pattern you should use
logger.emit("debug",
            message="Processing workflow step",
            category="workflow",
            step_name="agent_selection",
            agent_count=5)

# With error context
logger.emit("debug",
            message="Tool execution failed",
            category="tool_execution",
            tool_name="rag_tool",
            error=str(e),
            input_data=input_data)

# With performance metrics
logger.emit("debug",
            message="Deduplication completed",
            category="dedupe_tool",
            input_count=100,
            output_count=80,
            duration_ms=150)
```

**Why this pattern is mandatory:**
- **Full Event Integration**: Goes through your complete event pipeline
- **Schema Validation**: Uses your Pydantic event models
- **Context Injection**: Automatic workflow/agent/session context
- **Sink Distribution**: Goes to all configured sinks (JSONL, console, OTEL, etc.)
- **Consistent API**: Same pattern as other event types (`logger.emit("error", ...)`)
- **No Abstraction**: Direct access to the logging manager

#### **❌ INCORRECT: Legacy Debug Patterns (DO NOT USE)**

**Avoid these patterns:**
```python
# ❌ DON'T USE: Standard Python logging (bypasses event system)
logger.debug("Processing workflow step")

# ❌ DON'T USE: Debug manager abstraction (unnecessary layer)
from core.tools.logging.debug import debug
debug.log("Processing workflow step", category="workflow")

# ❌ DON'T USE: Display debug (deprecated)
display.debug("Processing workflow step")
```

**Why these are wrong:**
- **Bypass Event System**: Don't go through your unified logging pipeline
- **No Context Injection**: Missing workflow/agent/session context
- **Limited Sink Distribution**: May not reach all configured outputs
- **Inconsistent API**: Different patterns for different log levels
- **Schema Bypass**: Skip Pydantic validation and defaults

#### **Debug Event Schema**

Debug events support arbitrary fields for maximum flexibility:

```python
# Basic debug
logger.emit("debug",
            message="Simple debug message",
            category="general")

# With arbitrary context
logger.emit("debug",
            message="Complex operation",
            category="business_logic",
            user_id=123,
            operation_type="data_transformation",
            input_size=1024,
            processing_stage="validation",
            custom_field="any_value_you_need")
```

#### **Debug Categories**

Use consistent categories for better organization:

```python
# Common debug categories
"workflow"          # Workflow execution and state
"agent"             # Agent operations and decisions
"tool"              # Tool execution and results
"data"              # Data processing and transformation
"performance"       # Timing and resource usage
"error"             # Error context and debugging
"validation"        # Input/output validation
"integration"       # External service calls
"cache"             # Cache operations and hits/misses
"general"           # General debugging (default)
```

### **Context Management**

#### **Workflow Context**
```python
from core.tools.logging.context import WorkflowContext

with WorkflowContext("agent_creation", goal="Create agent"):
    # All events automatically include workflow context
    logger.emit("node_start", node_name="designer")
    logger.emit("agent_output", agent_name="DesignerAgent", output="...")
```

#### **Agent Context**
```python
from core.tools.logging.context import AgentContext

with AgentContext("designer_agent", model="gpt-4"):
    # All events automatically include agent context
    logger.emit("agent_run", task="Generate specification")
    logger.emit("llm_response", prompt_tokens=100, completion_tokens=50)
```

### **Sink Registration**

#### **Custom Sink Implementation**
```python
from core.tools.logging.base import BaseSink

class CustomSink(BaseSink):
    def handle(self, event: Dict[str, Any]):
        print(f"Custom sink received: {event['type']}")

# Register sink
custom_sink = CustomSink()
logger.register_sink(custom_sink, priority=50, is_sync=True)
```

#### **Sink Configuration**
```python
# Register with specific settings
logger.register_sink(
    sink=custom_sink,
    priority=50,                    # Lower = earlier execution
    is_sync=True,                   # Sync processing
    enable_circuit_breaker=True     # Circuit breaker protection
)
```

---

## Configuration

### **Environment Variables**

```bash
# Core configuration
LOG_LEVEL=DEBUG                    # Global log level
LOG_SCHEMA_VALIDATION=true         # Enable schema validation

# Sink control
LOG_DISPLAY_TAP=true               # Display sink diagnostics
LOG_CONSOLE=true                   # Console sink enable
LOG_JSONFILE_PATH="logs/app.jsonl" # JSON file path
LOG_OTEL_ENDPOINT="localhost:4317" # OpenTelemetry endpoint
```

### **Configuration Structure**

```python
from core.tools.logging.config import UnifiedLoggingConfig

# Configuration automatically loaded from environment
config = UnifiedLoggingConfig.from_env()

# Check configuration
print(f"Log level: {config.log_level}")
print(f"Display sink enabled: {config.sinks['display'].enabled}")
```

---

## Best Practices

### **Event Design**

- **Use Pydantic Models**: Compile-time validation and automatic defaults
- **Consistent Naming**: Lowercase with underscores (`workflow_start`, `agent_output`)
- **Minimal Required Fields**: Use defaults for optional fields
- **Context Injection**: Always use context managers for workflow/agent context
- **Type Safety**: Leverage Pydantic for robust event handling

### **Sink Strategy**

- **Priority Order**: Display (10) → Logging (20) → Telemetry (30)
- **Sync vs Async**: Sync for fast operations, async for slow external services
- **Circuit Breaker**: Always enable for external service sinks
- **Error Handling**: Implement proper error handling in custom sinks

### **Configuration**

- **Environment Variables**: Use for all configuration
- **Validation**: Validate configuration at startup
- **Defaults**: Provide sensible defaults for all options
- **Testing**: Test sinks in isolation

---

## Troubleshooting

### **Common Issues**

- **Event Validation Failures**: Check schema and required fields
- **Sink Failures**: Verify configuration and external service availability
- **Circuit Breaker**: Check if circuit breaker has tripped

### **State Tracing Issues**

- **Events Not Appearing in Logs**: Check if `ENABLE_STATE_TRACE=true` is set
- **Missing Pydantic Models**: Ensure state tracing event models are imported
- **File Sink Not Writing**: Events may be buffered - check buffer size and flush interval

### **JSON Sink Buffering Issues**

- **Events Missing from File**: Events are buffered by default
  - **Solution**: Wait for automatic flush (1 second) or call `json_sink.flush()`
  - **Check**: Monitor `write_count` and `last_write_time` attributes
- **High Memory Usage**: Large buffer size can consume memory
  - **Solution**: Reduce `buffer_size` or increase `flush_interval`
- **File Not Rotating**: Check `max_bytes` and `backup_count` settings

### **Debug Tools**

```python
# Enable tap sink for diagnostics
logger.register_tap_sink()

# Check recorded events
logger.print_tap_diagnostics()
```

---

## Summary

The Unified Logging System provides a robust foundation for event-driven architecture. It unifies event emission, validation, and distribution while maintaining flexibility for different output destinations.

**Key Benefits**:
- **Type Safety**: Compile-time validation via Pydantic
- **Performance**: Async-first design with sync fallbacks
- **Flexibility**: Priority-based sink execution
- **Resilience**: Circuit breaker protection and error isolation

**Use Cases**:
- Workflow execution monitoring
- Agent activity tracking
- System observability
- Debug and diagnostics
- Performance monitoring
