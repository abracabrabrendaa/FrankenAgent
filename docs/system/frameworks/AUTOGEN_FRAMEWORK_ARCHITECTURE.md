# AutoGen Framework Architecture

## Executive Summary

The AutoGen framework implements a **TaskRunner wrapper pattern** that bridges AutoGen's interface to your existing CollaborationManager system. It provides a production-ready compatibility layer allowing AutoGen Teams to use your collaboration infrastructure without modification.

## Architecture Overview

### Core Design Pattern
```
AutoGen Task → CMRunner → CMTranslator → Workflow State → CollaborationManager
     ↓              ↓           ↓              ↓              ↓
TaskRunner    Execution    State Merge    Pattern Logic    Agent Execution
Interface     Context      Task + State   Speaker Selection  Response Generation
     ↓              ↓           ↓              ↓              ↓
TaskResult ← Streaming ← RouterPump ← Delta Stream ← Collaboration Output
```

## Component Architecture

### 1. Entry Point: CMRunner (`core/runner.py`)

**Purpose**: Main TaskRunner implementation wrapping CollaborationManager

**Key Responsibilities**:
- Implements AutoGen's TaskRunner protocol
- Manages execution context and resource allocation
- Coordinates between AutoGen interface and workflow system
- Handles both synchronous and streaming execution

**Interface Methods**:
```python
class CMRunner(TaskRunner):
    async def run(self, task, cancellation_token=None, output_task_messages=True) -> TaskResult
    async def run_stream(self, task, cancellation_token=None, output_task_messages=True) -> AsyncGenerator
```

**Integration Points**:
- Uses `CMTranslator` for format conversion
- Delegates to `EnhancedCollaborationManager`
- Maintains execution context via `exec_scope`

### 2. Message Translation Layer (`core/streaming.py`)

**CMTranslator**: Converts AutoGen task formats to workflow state
- **State Preservation**: Maintains existing workflow context
- **Task Merging**: Converts tasks to workflow messages
- **Format Handling**: Supports string, message, and sequence inputs

**RouterPump**: Handles streaming delta generation
- **Real-time Output**: Yields streaming chunks from router outputs
- **Cancellation Support**: Proper cleanup on cancellation
- **Queue Management**: Monitors agent output queues

**State Conversion Logic**:
```python
def task_to_state(self, task, existing_state=None) -> Dict[str, Any]:
    # Start with existing state
    wf_state = existing_state.copy() if existing_state else {}
    
    # Convert task to messages and merge
    if isinstance(task, str):
        wf_state["messages"].append({"content": task, "source": "user"})
        wf_state["user_request"] = task
        wf_state["input"] = task
    
    return wf_state
```

### 3. Communication Infrastructure (`comms/`)

**Message Types**: AutoGen-compatible message classes
- **BaseMessage**: Abstract base with serialization support
- **BaseChatMessage**: Chat message with source and metadata
- **TextMessage**: Text-only message with streaming metadata
- **ThoughtEvent**: Model thought process events

**MessageConverter**: Unified conversion utility
- **Format Normalization**: Consistent message handling
- **Delta Conversion**: Streaming chunk to message conversion
- **Metadata Preservation**: Maintains streaming and source information

**Type Safety**: Pydantic-based validation throughout

### 4. Base Framework (`base/`)

**Task Protocol**: Defines execution interface
```python
class TaskRunner(Protocol):
    async def run(self, task, cancellation_token=None, output_task_messages=True) -> TaskResult
    async def run_stream(self, task, cancellation_token=None, output_task_messages=True) -> AsyncGenerator
```

**Shared Types**: Common data structures
- **CMMessage**: Collaboration manager message structure
- **CMMetadata**: Execution metadata and history
- **CMResult**: Final execution result with context

**Constants**: System-wide configuration values
- **Streaming**: Pump intervals and timing
- **Status**: Execution state values
- **Metadata**: Key names and defaults

**Conversation Helper**: Multi-turn streaming orchestration
- **Step-by-step Execution**: Orchestrates collaboration steps
- **Streaming Coordination**: Manages delta streams per step
- **Cancellation Handling**: Proper cleanup on interruption

### 5. Collaboration Patterns (`collaboration/`)

**BasePattern**: Abstract interface for collaboration patterns
```python
class BasePattern(ABC):
    @abstractmethod
    async def next_agent(self, agents: List[str], current_state: Optional[Dict[str, Any]] = None) -> tuple[str, Dict[str, Any]]
    
    def should_continue(self, turn_number: int, max_turns: int) -> bool
    def update_session_state(self, **kwargs) -> None
```

**Pattern Implementations**:

**RoundRobinPattern**: Sequential turn-taking
- **Algorithm**: Lifted directly from AutoGen's proven implementation
- **State Management**: Tracks current index for cycling
- **Single Agent**: Handles single-agent edge case gracefully

**SelectorPattern**: AI-driven speaker selection
- **Prompt-based**: Configurable selection prompts
- **Validation**: Prevents repeated consecutive speakers
- **Attempt Limits**: Configurable maximum selection attempts

**SwarmPattern**: Dynamic handoff-based collaboration
- **Initial Speaker**: Configurable starting agent
- **Handoff Validation**: Ensures proper message targeting
- **Flexible Routing**: Dynamic agent selection based on context

**Pattern Registry**: Dynamic pattern loading
- **Configuration-driven**: Patterns loaded from configuration
- **Extensible**: Easy addition of new patterns
- **Validation**: Pattern-specific configuration validation

## Configuration System

### CollaborationConfig Structure
```python
class CollaborationConfig(BaseModel):
    pattern_type: str          # round_robin, selector, swarm
    agents: List[str]          # Agent names to collaborate
    max_turns: int             # Maximum collaboration turns
    pattern_config: Dict       # Pattern-specific settings
    termination_keywords: List # Keywords that end collaboration
    session_name: str          # Human-readable session name
    debug_mode: bool           # Enable debug logging
```

### Pattern-Specific Configurations

**RoundRobinConfig**:
- `start_index`: Starting agent index
- `cycle_reset`: Whether to reset cycle on completion

**SelectorConfig**:
- `selector_prompt`: AI prompt for speaker selection
- `allow_repeated_speaker`: Consecutive speaker rules
- `max_selector_attempts`: Maximum AI selection attempts

**SwarmConfig**:
- `initial_speaker`: Starting agent for swarm
- `handoff_validation`: Message target validation

## Data Flow & Integration

### 1. Task Execution Flow
1. **Task Input**: AutoGen task (string, message, or sequence)
2. **State Conversion**: CMTranslator merges task with existing workflow state
3. **Collaboration Setup**: Initialize collaboration with agent instances
4. **Pattern Execution**: Execute collaboration using configured pattern
5. **Result Conversion**: Convert collaboration output to TaskResult

### 2. Streaming Flow
1. **Step Initiation**: Begin collaboration step with workflow state
2. **Delta Subscription**: Subscribe to step-scoped streaming output
3. **Chunk Generation**: RouterPump yields real-time deltas
4. **Message Conversion**: Convert deltas to AutoGen message format
5. **Result Emission**: Yield final TaskResult with complete history

### 3. State Management
- **Workflow Context**: Preserves existing workflow state
- **Task Integration**: Merges AutoGen tasks into workflow context
- **Pattern State**: Maintains pattern-specific execution state
- **Session Continuity**: Ensures collaboration context flows through execution

## Integration with Main System

### WorkflowExecutor Integration
- **Engine Routing**: AutoGen workflows routed to AutoGenEngineAdapter
- **Resource Management**: Execution context and resource allocation
- **HITL Support**: Maintains audit trails and human interaction points

### Engine Registry Validation
- **Configuration Validation**: AutoGen-specific field requirements
- **Pattern Validation**: Ensures valid collaboration patterns
- **Field Constraints**: Required/forbidden field validation

### Resource Orchestration
- **Execution Isolation**: Separate resource contexts per workflow run
- **Context Management**: Proper execution scope and cleanup
- **Audit Integration**: Persistent HITL audit system

## Best Practices & Design Principles

### 1. Compatibility Without Modification
- **Wrapper Pattern**: No changes to core CollaborationManager
- **Interface Adherence**: Full AutoGen TaskRunner protocol compliance
- **State Preservation**: Maintains existing workflow context

### 2. Lean Architecture
- **Simplified Configuration**: Avoids AutoGen's over-engineering
- **Pydantic Validation**: Leverages existing validation infrastructure
- **Stateless Patterns**: Clean separation of concerns

### 3. Streaming-First Design
- **Real-time Output**: Streaming is the default execution model
- **Delta Generation**: Efficient streaming chunk production
- **Resource Management**: Proper cleanup and cancellation handling

### 4. Error Handling & Resilience
- **Graceful Degradation**: Fallback mechanisms for failures
- **Error Propagation**: Proper error bubbling with context
- **Resource Cleanup**: Cancellation token handling and cleanup

## Performance Characteristics

### Streaming Performance
- **Delta Generation**: 30ms pump intervals for real-time output
- **Memory Efficiency**: Streaming chunks without full message buffering
- **Cancellation Support**: Immediate cleanup on interruption

### State Management
- **Context Preservation**: Efficient state merging and extension
- **Pattern Efficiency**: Stateless pattern operation for scalability
- **Resource Isolation**: Separate execution contexts prevent interference

## Development Guidelines

### Adding New Patterns
1. **Implement BasePattern**: Extend abstract base class
2. **Configuration**: Add pattern-specific configuration class
3. **Registry**: Register pattern in dynamic pattern registry
4. **Validation**: Add pattern-specific validation rules

### Message Format Extensions
1. **Extend BaseMessage**: Create new message types
2. **Converter Support**: Add conversion methods to MessageConverter
3. **Type Safety**: Ensure Pydantic validation compatibility
4. **Metadata Support**: Include necessary streaming metadata

### Configuration Extensions
1. **Schema Extension**: Add new fields to CollaborationConfig
2. **Validation Rules**: Implement field-specific validation
3. **Default Values**: Provide sensible defaults for new fields
4. **Documentation**: Update configuration documentation

---

*This document provides a comprehensive overview of the AutoGen framework architecture. For detailed implementation specifics, see the individual component source files.*
