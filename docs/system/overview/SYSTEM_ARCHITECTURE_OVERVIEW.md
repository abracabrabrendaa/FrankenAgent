# System Architecture Overview

## Executive Summary

The MVP system implements a **multi-engine workflow orchestration framework** that provides a unified interface for executing workflows across three distinct AI collaboration frameworks: LangGraph, AutoGen, and CrewAI. The architecture follows clean separation of concerns with engine-agnostic orchestration, configuration-driven validation, and specialized adapters for each framework.

## System Entry Point: CLI Runner

### CLI Architecture (`cli_runner.py`)

The CLI runner serves as the main entry point, providing:

- **Dynamic workflow discovery** from `config/workflows/` directory
- **Engine-aware routing** based on workflow configuration
- **Graceful shutdown handling** for long-running workflows
- **HITL audit system initialization** for human-in-the-loop operations
- **Unified input handling** with JSON overrides and defaults

#### Key CLI Commands
```bash
# List available workflows
mvp list

# Run AutoGen compatibility mode
mvp autogen "task description" --config path/to/config.json

# Execute specific workflow
mvp workflow_name --inputs '{"key": "value"}' --goal "objective"
```

#### CLI Best Practices
- **Environment setup**: Load `.env` before any app imports
- **Logging bootstrap**: Initialize logging system before workflow execution
- **Signal handling**: Implement graceful shutdown for checkpoint operations
- **Input validation**: Parse JSON inputs with fallback to string handling
- **Error propagation**: Exit with proper error codes and tracebacks

## Core Orchestration Layer

### WorkflowExecutor (`core/workflows/main/workflow_executor.py`)

The WorkflowExecutor serves as the **pure orchestration layer** that:

- **Delegates execution** to engine-specific adapters
- **Manages resource orchestration** via ResourceOrchestrator
- **Coordinates streaming** and HITL capabilities
- **Maintains audit trails** for execution tracking

#### Architecture Principles
```python
class WorkflowExecutor:
    def __init__(self, config_loader, streaming_manager=None):
        self.engine_adapters = {
            "autogen": AutoGenEngineAdapter(),
            "langgraph": LangGraphEngineAdapter(),
            "crewai": CrewAIEngineAdapter()
        }
```

#### Best Practices
- **Pure orchestration**: No engine-specific logic in executor
- **Resource management**: Single point for execution ID generation
- **Adapter pattern**: Consistent interface across all engines
- **Audit integration**: Persistent HITL audit system initialization

### Engine Registry (`core/engines/__init__.py`)

The EngineRegistry provides **dynamic engine configuration management**:

- **YAML-based configuration** loading from `config/engines/`
- **Schema validation** against engine-specific rules
- **Port configuration** for engine integration
- **Field validation** (required, forbidden, optional)

#### Configuration Structure
```yaml
name: "LangGraph"
description: "Node-based workflow engine with conditional routing"
field_rules:
  required_fields:
    - field: "nodes"
      type: "list"
      min_length: 1
  forbidden_fields:
    - field: "pattern"
      reason: "LangGraph uses nodes/edges instead of patterns"
```

#### Validation Best Practices
- **Engine-specific rules**: Each engine defines its validation schema
- **Fail-fast validation**: Catch configuration errors early
- **Type checking**: Validate field types and constraints
- **Custom validators**: Extensible validation framework

## Framework Integration Layer

### Engine Adapters (`core/workflows/main/engine_adapters/`)

Engine adapters implement the **BaseEngineAdapter interface**:

```python
class BaseEngineAdapter(ABC):
    @abstractmethod
    async def execute(
        self, 
        config: WorkflowConfig, 
        inputs: Dict[str, Any], 
        goal: Optional[str] = None,
        execution_id: Optional[str] = None,
        checkpointer=None,
        timeout: float = 300.0,
        streaming_manager=None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        pass
```

#### Adapter Responsibilities
- **Engine-specific execution**: Handle framework-specific logic
- **Configuration translation**: Convert unified config to framework format
- **Streaming coordination**: Manage real-time output streams
- **HITL integration**: Coordinate human interaction points

### LangGraph Framework (`core/frameworks/langgraph/`)

**Status**: Production-ready with full feature support

#### Core Components
- **LGWorkflowRunner**: Deterministic start/resume with plugin lifecycle
- **Graph Builder**: Node/edge construction utilities
- **HITL Integration**: Lazy agent factories for serialization safety

#### Key Features
- **Node-based workflows**: Explicit graph structure with conditional routing
- **SQLite checkpointing**: Persistent state management
- **Plugin system**: Node-level plugin configurations
- **Streaming support**: Real-time output generation

#### Best Practices
- **Checkpoint management**: Use file-backed SQLite, not `:memory:`
- **Lazy agent loading**: Avoid serialization issues in state
- **Plugin lifecycle**: Centralize via WorkflowExecutor
- **HITL gates**: Configure interrupt points for human decisions

### AutoGen Framework (`core/frameworks/autogen/`)

**Status**: Production-ready with collaboration patterns

#### Core Components
- **CMRunner**: TaskRunner wrapper for CollaborationManager
- **Streaming**: Real-time response handling
- **Message Conversion**: Unified communication interface

#### Key Features
- **Pattern-based collaboration**: round_robin, hierarchical, parallel, sequential
- **Agent communication**: Structured message passing
- **Streaming support**: Real-time interaction
- **HITL integration**: Human oversight capabilities

#### Best Practices
- **Pattern selection**: Use configuration-driven patterns
- **Message handling**: Leverage unified message converters
- **Collaboration setup**: Proper session state management
- **Error handling**: Graceful fallback for communication failures

### CrewAI Framework (`core/frameworks/crewai/`)

**Status**: Under development - limited feature set

#### Current Capabilities
- **Thin integration**: Minimal wrapper around CrewAI library
- **Agent configuration**: Declarative agent setup
- **Tool injection**: Dynamic tool resolution

#### Limitations
- **No streaming support**: Synchronous execution only
- **No HITL integration**: Human interaction not supported
- **No resumption**: Workflows cannot be paused/resumed
- **Basic checkpointing**: No persistent state management

#### Development Notes
- Focus on **declarative configuration** over imperative code
- **Tool resolution** via absolute imports for reliability
- **Agent simplicity** - keep CrewAI agents lightweight
- **Workflow-level tools** rather than per-agent tool management

## Configuration Management

### Workflow Configuration (`core/workflows/main/utils/workflow_config.py`)

Unified configuration structure supporting all engines:

```python
@dataclass
class WorkflowConfig:
    name: str
    nodes: Optional[List[WorkflowNode]] = None
    edges: Optional[List[WorkflowEdge]] = None
    engine: str = "langgraph"
    pattern: Optional[str] = None
    agents: Optional[Dict[str, Any]] = None
    tools: Optional[Dict[str, Any]] = None
    hitl_defaults: Optional[Dict[str, Any]] = None
```

#### Configuration Best Practices
- **Engine validation**: Use EngineRegistry for schema validation
- **Field constraints**: Define required/forbidden fields per engine
- **Version management**: Schema versioning for backward compatibility
- **Default values**: Sensible defaults with override capabilities

### Resource Orchestration (`core/workflows/main/utils/resource_orchestrator.py`)

Manages execution lifecycle and resource allocation:

- **Execution ID generation**: Unique identifiers for each run
- **Resource registration**: Attach resources to execution context
- **Cleanup coordination**: Proper resource deallocation

## System Integration Patterns

### HITL (Human-in-the-Loop) Integration

**Persistent audit system** for all workflows:

```python
# Initialize persistent HITL audit system
audit_dir = "data/audit"
file_store = FileStore(audit_dir)
persistent_audit = HitlAudit(store=file_store)
set_hitl_audit(persistent_audit)
```

#### HITL Best Practices
- **Audit persistence**: File-based storage for long-term tracking
- **Graceful fallback**: In-memory audit if persistent setup fails
- **CLI integration**: Interactive decision points via `--hitl-cli`
- **State preservation**: Maintain workflow state during human interaction

### Streaming Management

**Real-time output coordination** across engines:

- **Streaming adapters**: Engine-specific streaming implementations
- **Output coordination**: Unified streaming interface
- **HITL integration**: Human oversight of streaming content

### Error Handling Philosophy

**Fail-fast approach** with proper error propagation:

- **Early validation**: Catch configuration errors before execution
- **Exception propagation**: Let errors bubble to appropriate handlers
- **Graceful degradation**: Fallback mechanisms for non-critical failures
- **Audit logging**: Track all errors for debugging and improvement

## Performance and Scalability

### Resource Management
- **Execution isolation**: Separate resource contexts per workflow run
- **Memory management**: Proper cleanup of large objects and caches
- **Connection pooling**: Efficient resource reuse where appropriate

### Checkpointing Strategies
- **LangGraph**: SQLite-based persistent checkpointing
- **AutoGen**: Memory-based state management
- **CrewAI**: No checkpointing (under development)

## Security and Compliance

### Configuration Validation
- **Schema enforcement**: Strict validation of all configurations
- **Field constraints**: Prevent invalid or dangerous configurations
- **Engine isolation**: Framework-specific validation rules

### Audit and Logging
- **Structured logging**: Consistent log format across all components
- **Audit trails**: Complete execution history for compliance
- **HITL tracking**: Human decision point documentation

## Development Guidelines

### Code Organization
- **Separation of concerns**: Clear boundaries between layers
- **Adapter pattern**: Consistent interfaces across frameworks
- **Configuration-driven**: Minimize hardcoded values

### Testing Strategy
- **Unit testing**: Test individual components in isolation
- **Integration testing**: Verify framework interactions
- **Configuration testing**: Validate YAML configurations

### Documentation Standards
- **Architecture documentation**: High-level system overview
- **API documentation**: Clear interface definitions
- **Configuration examples**: Working configuration templates

## Future Development

### Planned Enhancements
- **Unified plugin system**: Cross-engine plugin architecture
- **Enhanced CrewAI support**: Streaming, HITL, and checkpointing
- **Cross-engine workflows**: Port workflows between frameworks
- **Advanced HITL patterns**: Sophisticated human interaction models

### Migration Paths
- **Configuration evolution**: Backward-compatible schema changes
- **Engine upgrades**: Smooth transitions between framework versions
- **Feature parity**: Consistent capabilities across all engines

---

*This document provides a high-level overview of the system architecture. For detailed implementation specifics of individual frameworks, see the separate framework documentation.*
