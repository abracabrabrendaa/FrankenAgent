# Event Bus Architecture Overview

**Last Updated**: 2025-01-27  
**Status**: Production Ready  
**Purpose**: Comprehensive documentation of the event bus architecture and how it integrates display and logging systems

---

## System Overview

The Event Bus System is a **unified event distribution and processing architecture** that provides structured event emission, validation, and routing to multiple destinations. It serves as the central nervous system for all workflow execution events, ensuring consistent handling, ordering, and distribution across the platform.

### Core Design Principles

- **Unified Event API**: Single `emit()` method for all event types
- **Type Safety**: Pydantic models for compile-time validation
- **Flexible Routing**: Multiple sinks with priority-based execution
- **Backward Compatibility**: Legacy event handlers continue to work
- **Performance**: Async-first design with sync fallbacks

---

## Architecture Components

### 1. **LoggingManager** - The Central Hub

**Location**: `core/tools/logging/manager.py`  
**Purpose**: Central coordinator for all event emission and management

**Key Responsibilities**:
- **Event Validation**: Pydantic model validation and schema compliance
- **Context Injection**: Automatic workflow, agent, and session context
- **Event Distribution**: Routes events to all registered sinks
- **Legacy Support**: Maintains event bus for existing handlers

**Core Methods**:
```python
def emit(self, event: Union[BaseEvent, str], **payload):
    """Unified event emission with validation and distribution"""
    # 1. Input validation (Pydantic or legacy)
    # 2. Schema validation with defaults
    # 3. Context injection
    # 4. Structured logging
    # 5. Sink distribution
    # 6. Event bus emission
```

### 2. **SinkManager** - Event Routing Engine

**Location**: `core/tools/logging/sink_manager.py`  
**Purpose**: Manages sink registration, dispatch, and execution order

**Key Features**:
- **Priority-Based Execution**: Lower priority = earlier execution
- **Sync/Async Handling**: Sync sinks first, then async sinks
- **Circuit Breaker Protection**: Resilience against sink failures
- **Event Filtering**: Per-sink event filtering and routing

**Sink Registration**:
```python
def register_sink(self, sink: BaseSink, priority: int = 100, 
                 is_sync: bool = False, enable_circuit_breaker: bool = True):
    """Register sink with priority and execution behavior"""
```

### 3. **Event Bus** - Legacy Compatibility Layer

**Location**: `pyee.AsyncIOEventEmitter` (via LoggingManager)  
**Purpose**: Provides backward compatibility for existing event handlers

**Features**:
- **Non-blocking Emission**: Async event distribution
- **Bus ID Tracking**: Diagnostic information for debugging
- **Error Isolation**: Failures don't break event flow

---

## Event Flow Architecture

### **Complete Event Pipeline**

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Event Source  │    │   LoggingManager │    │   SinkManager   │
│   (Workflow/    │───▶│   (Validation &  │───▶│   (Routing &    │
│   Agent)        │    │    Context)      │    │   Execution)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
   Event Emission         Event Processing         Event Distribution
   (workflow_start,       (Validation,            (Priority-based
    node_start, etc.)      Context injection)      sink execution)
```

### **Event Processing Stages**

#### **Stage 1: Input Validation**
```python
# Pydantic Model Path (Recommended)
event = WorkflowStartEvent(workflow_name="test", goal="test goal")
logger.emit(event)  # Compile-time validation

# Legacy String Path (Backward Compatible)
logger.emit("workflow_start", workflow_name="test", goal="test goal")
```

#### **Stage 2: Schema Validation**
- **Schema Loading**: From `core/config/event_schema.json`
- **Field Validation**: Required fields, types, constraints
- **Default Application**: Missing fields filled with defaults
- **Version Tracking**: Schema version added to events

#### **Stage 3: Context Injection**
- **Workflow Context**: Current workflow name, ID, depth
- **Agent Context**: Current agent, model, session
- **Session Context**: Thread ID, run ID, pattern type
- **Depth Tracking**: Nested workflow support

#### **Stage 4: Event Distribution**
- **Structured Logging**: Via structlog integration
- **Sink Routing**: Events sent to all registered sinks
- **Priority Execution**: Sync sinks first, then async
- **Legacy Support**: Event bus emission for existing handlers

---

## Event Types and Schemas

### **Core Event Categories**

#### **Workflow Events**
- `workflow_start` - Workflow beginning
- `workflow_end` - Workflow completion
- `workflow_summary` - Workflow summary
- `workflow_pending` - Workflow interruption

#### **Node Events**
- `node_start` - Node execution start
- `node_end` - Node execution completion
- `node_progress` - Node execution progress

#### **Agent Events**
- `agent_start` - Agent execution start
- `agent_output` - Agent execution results
- `agent_run` - Agent execution
- `agent_completion` - Agent execution completion

#### **System Events**
- `debug` - Debug information
- `error` - Error conditions
- `llm_response` - LLM interaction results

### **Event Schema Management**

**Location**: `core/tools/logging/event_definitions.py`  
**Purpose**: Comprehensive event schema with defaults and validation

**Features**:
- **Dynamic Loading**: From configuration files
- **Comprehensive Defaults**: All optional fields have sensible defaults
- **Version Management**: Schema versioning and backward compatibility
- **Validation Rules**: Field constraints and type checking

---

## Sink System Architecture

### **Sink Types and Purposes**

#### **Core Sinks**
- **DisplaySink**: Routes events to display system
- **JsonFileSink**: JSONL file logging
- **ConsoleSink**: Human-readable console output
- **OTELSink**: OpenTelemetry integration

#### **Specialized Sinks**
- **SummarySink**: Workflow summary generation
- **MetricsSink**: Prometheus metrics
- **GuardrailsSink**: Safety monitoring
- **ContextInjectionSink**: Context debugging

### **Sink Execution Model**

#### **Priority-Based Execution**
```python
# Sink registration with priorities
logger.register_sink(display_sink, priority=10, is_sync=True)    # First
logger.register_sink(json_sink, priority=20, is_sync=True)       # Second
logger.register_sink(otel_sink, priority=30, is_sync=False)      # Third (async)
```

#### **Sync vs Async Processing**
- **Sync Sinks**: Processed immediately, in priority order
- **Async Sinks**: Processed after sync sinks, in priority order
- **Circuit Breaker**: Protection against sink failures

---

## Configuration and Environment

### **Environment Variables**

#### **Core Configuration**
```bash
# Logging level control
LOG_LEVEL=DEBUG               # Global log level
LOG_SCHEMA_VALIDATION=true    # Enable schema validation

# Sink control
LOG_DISPLAY_TAP=true          # Display sink diagnostics
LOG_CONSOLE=true              # Console sink enable
```

#### **Display Integration**
```bash
# Display mode control
DISPLAY_MODE=detailed         # Display verbosity
DISPLAY_COLOR=true            # Terminal color support
```

### **Configuration Files**

#### **Unified Logging Config**
**Location**: `core/tools/logging/config.py`  
**Purpose**: Centralized configuration for all logging components

**Features**:
- **Per-sink Configuration**: Enable/disable, filtering, levels
- **Environment Integration**: Automatic environment variable loading
- **Validation**: Pydantic-based configuration validation
- **Extensibility**: Easy addition of new sink types

---

## Integration Points

### **1. Display System Integration**

**Integration Method**: DisplaySink as logging sink  
**Benefits**:
- **Unified Event Flow**: All events flow through same pipeline
- **Consistent Ordering**: Events processed in workflow order
- **Context Preservation**: Full event context available to display
- **Performance**: Non-blocking event processing

### **2. Workflow System Integration**

**Integration Method**: Direct event emission from workflow runners  
**Benefits**:
- **Automatic Context**: Workflow context automatically injected
- **Thread Isolation**: Per-workflow event ordering
- **State Tracking**: Workflow state preserved in events

### **3. Agent System Integration**

**Integration Method**: Injected logger service  
**Benefits**:
- **Agent Context**: Agent metadata automatically included
- **Execution Tracking**: Agent execution events captured
- **Output Mapping**: Agent outputs mapped to display fields

---

## Performance and Scalability

### **Performance Characteristics**

#### **Event Processing**
- **Validation**: ~1-5ms per event (schema + Pydantic)
- **Context Injection**: ~0.1-1ms per event
- **Sink Distribution**: ~1-10ms per event (depends on sink count)

#### **Memory Usage**
- **Event Queues**: Bounded per thread (default: 1000 events)
- **Context Storage**: Minimal per workflow
- **Sink State**: Varies by sink type

### **Scalability Features**

#### **Horizontal Scaling**
- **Thread Isolation**: Events isolated by execution context
- **Async Processing**: Non-blocking sink execution
- **Circuit Breaker**: Protection against sink failures

#### **Vertical Scaling**
- **Priority Queues**: Efficient sink execution ordering
- **Event Filtering**: Per-sink event filtering
- **Memory Management**: Bounded queues prevent memory issues

---

## Error Handling and Resilience

### **Error Handling Strategy**

#### **Fail-Fast Philosophy**
- **Validation Errors**: Events rejected if schema invalid
- **Context Errors**: Events processed with available context
- **Sink Errors**: Individual sink failures don't break pipeline

#### **Circuit Breaker Protection**
- **Automatic Wrapping**: Sinks automatically wrapped with circuit breaker
- **Failure Detection**: Repeated failures trigger circuit breaker
- **Recovery**: Automatic recovery after timeout period

### **Resilience Features**

#### **Event Persistence**
- **JSONL Logging**: All events persisted to files
- **Structured Format**: Machine-readable event logs
- **Rotation**: Automatic log file rotation and management

#### **Diagnostic Tools**
- **Tap Sinks**: Record all events for analysis
- **Bus ID Tracking**: Unique identifiers for debugging
- **Context Injection**: Automatic context for troubleshooting

---

## Best Practices

### **Event Design**

#### **Event Naming**
- **Consistent Naming**: Use lowercase with underscores
- **Descriptive Names**: Clear indication of event purpose
- **Hierarchical Structure**: Group related events logically

#### **Event Payloads**
- **Required Fields**: Keep required fields minimal
- **Optional Fields**: Use defaults for optional fields
- **Context Fields**: Include relevant context information

### **Sink Implementation**

#### **Performance Considerations**
- **Sync vs Async**: Use sync for fast operations, async for slow
- **Priority Setting**: Set appropriate priorities for sinks
- **Error Handling**: Implement proper error handling and recovery

#### **Configuration**
- **Environment Variables**: Use environment variables for configuration
- **Default Values**: Provide sensible defaults for all options
- **Validation**: Validate configuration at startup

### **Integration Patterns**

#### **Event Emission**
- **Use Pydantic Models**: Prefer models over string-based emission
- **Include Context**: Always include relevant context information
- **Error Handling**: Handle validation errors gracefully

#### **Sink Registration**
- **Appropriate Priorities**: Set priorities based on execution order needs
- **Sync/Async Choice**: Choose based on sink performance characteristics
- **Circuit Breaker**: Enable for external service sinks

---

## Troubleshooting and Debugging

### **Common Issues**

#### **Event Validation Failures**
- **Schema Mismatch**: Check event schema against expected format
- **Missing Fields**: Ensure required fields are provided
- **Type Errors**: Verify field types match schema expectations

#### **Sink Failures**
- **Circuit Breaker**: Check if circuit breaker has tripped
- **Configuration**: Verify sink configuration is correct
- **Dependencies**: Check external service availability

### **Debug Tools**

#### **Tap Sinks**
```python
# Enable tap sink for diagnostics
logger.register_tap_sink()

# Check recorded events
logger.print_tap_diagnostics()
```

#### **Event Bus Diagnostics**
- **Bus ID Tracking**: Each event has unique bus ID
- **Context Information**: Full context available in events
- **Sink Registration**: Check sink registration status

---

## Future Enhancements

### **Planned Features**

#### **Advanced Event Routing**
- **Conditional Routing**: Route events based on content
- **Event Transformation**: Transform events before sink delivery
- **Load Balancing**: Distribute events across multiple sinks

#### **Enhanced Monitoring**
- **Performance Metrics**: Detailed performance tracking
- **Health Checks**: Sink health monitoring
- **Alerting**: Automatic failure notifications

### **Architecture Evolution**

#### **Microservice Support**
- **Distributed Events**: Cross-service event distribution
- **Event Streaming**: Real-time event streaming
- **Event Sourcing**: Event-driven data persistence

#### **Advanced Patterns**
- **Event Replay**: Replay events for debugging
- **Event Correlation**: Correlate related events
- **Event Analytics**: Event pattern analysis

---

## Summary

The Event Bus System provides a robust, scalable foundation for event-driven architecture across the platform. By unifying event emission, validation, and distribution, it ensures consistent event handling while maintaining flexibility for different output destinations and backward compatibility for existing systems.

The architecture's key strengths are:
- **Unified API**: Single point for all event emission
- **Type Safety**: Compile-time validation via Pydantic
- **Flexible Routing**: Priority-based sink execution
- **Performance**: Async-first design with sync fallbacks
- **Resilience**: Circuit breaker protection and error isolation
- **Extensibility**: Easy addition of new event types and sinks

This system serves as the foundation for all workflow execution monitoring, debugging, and observability across the platform.
