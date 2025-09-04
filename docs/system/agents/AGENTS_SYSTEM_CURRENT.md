# Agents System - Current Implementation

**Last Updated**: 2025-01-27  
**Status**: Production Ready  
**Purpose**: Comprehensive documentation of the current agents system architecture and usage

---

## Related Documents
- **Historical Progression**: See `AGENTS_SYSTEM_HISTORY.md` for system evolution
- **Component Usage**: See `COMPONENT_USAGE_GUIDE.md` for implementation patterns
- **Architecture Overview**: See `ARCHITECTURE_CURRENT_STATE.md` for system-wide architecture
- **Framework Integration**: See `AGENTS_FRAMEWORK_INTEGRATION.md` for framework-specific usage

---

## System Overview

The current agents system is a **dual-mode architecture** that supports both interactive chat (via AutoGen) and deterministic workflows (via LangGraph). The system follows a **minimal, service-oriented design** with clear separation of concerns and strict, config-driven agent loading.

### Core Design Principles
- **Minimal Agent Contract**: Agents only implement business logic via `_brain()` method
- **Service Injection**: All external dependencies injected via `ctx["svc"]` context
- **Unified Prompt Building**: Single `compose_prompt()` method for all execution modes
- **Strict Resolution**: No auto-discovery, exact config-driven loading only
- **Metadata Separation**: User-facing metadata vs internal telemetry separation

### Framework Integration Notes

**Note 1: Port System (Mandatory Translation Layer)**
Agents are **never used directly** by external frameworks. Instead, they are automatically wrapped in **port adapters** that provide framework-specific interfaces:

- **AutoGenPort**: Wraps agents for AutoGen chat integration with streaming support
- **LangGraphPort**: Wraps agents for LangGraph workflow execution with state management
- **Port Creation**: WorkflowExecutor automatically creates appropriate ports based on engine configuration
- **Framework Translation**: Ports handle all message/data translation between internal agent format and framework requirements

**Note 2: Framework-Specific Usage Patterns**
The same agent works in both frameworks but with different execution patterns:

- **AutoGen Mode**: Interactive chat with session management, turn numbers, and conversation history
- **LangGraph Mode**: Batch workflow execution with structured inputs, state management, and checkpointing
- **Context Differences**: Chat mode includes session/turn management; workflow mode focuses on state and data flow
- **Port Delegation**: All framework interactions go through ports, which delegate to the unified AgentExecutor

---

## Architecture Components

### 1. BaseAgent (Identity + Contract Only)
**Location**: `core/agents/core/infra/agno_base.py`

**Purpose**: Minimal agent interface with no external dependencies or runtime concerns.

**Key Characteristics**:
- **Identity**: name, role, goal, backstory (immutable after construction)
- **Contract**: Abstract `_brain(ctx)` method that agents must implement
- **No Runtime Logic**: No LLM calls, memory access, or external dependencies
- **Prompt Composition**: Optional `compose_prompt(ctx)` method with default delegation

**Required Implementation**:
- `_brain(ctx)` method returning standardized dict with `reply`, `metadata`, and optional `artifacts`
- Constructor calling `super().__init__()` with identity parameters

### 2. AgentExecutor (Unified Routing + Service Injection)
**Location**: `core/agents/core/executor/agent_executor.py`

**Purpose**: Orchestrates agent execution across different modes and injects all required services.

**Key Methods**:
- `execute(engine, mode, inputs)` - Main entry point routing between engines
- `_chat(msg)` - Chat mode execution with AutoGen integration
- `_stream_chat(msg)` - Streaming chat execution
- `_workflow(inputs)` - Workflow mode execution for LangGraph

**Service Injection Pattern**:
All services are injected via `ctx["svc"]` dictionary:
- `ctx["svc"]["inference"]` - LLM calling and streaming
- `ctx["svc"]["memory"]` - Session history and persistence
- `ctx["svc"]["prompt"]` - Prompt building and composition
- `ctx["svc"]["telemetry"]` - Structured logging and metrics

### 3. Port System (Framework Translation Layer)
**Location**: `core/workflows/main/ports/`

**Purpose**: Provides framework-specific interfaces while delegating execution to unified AgentExecutor.

**Key Components**:
- **BasePort**: Abstract base class defining port interface
- **AutoGenPort**: AutoGen integration with chat and streaming support
- **LangGraphPort**: LangGraph integration with workflow execution
- **Port Factory**: Centralized port creation based on engine configuration

**Port Responsibilities**:
- **Framework Translation**: Convert between internal and framework-specific formats
- **Message Routing**: Handle framework-specific message types and patterns
- **State Management**: Maintain framework-specific state and lifecycle
- **Integration Hooks**: Connect to framework-specific events and callbacks

### 4. SimpleAgentRegistry (Strict, Config-Driven Loading)
**Location**: `core/agents/updated_registry/registry.py`

**Purpose**: Central agent registry with strict resolution rules and type safety.

**Key Features**:
- **Exact Resolution Only**: No discovery or priority-based loading
- **Type Safety**: Pydantic models for agent metadata validation
- **Lazy Loading**: Agents loaded only when needed by workflows
- **Workflow-Scoped Caching**: Individual agent instances cached per workflow

**Resolution Rules**:
1. Use exact values from workflow config if provided (`module` and `class`)
2. Otherwise, find exactly one `<agent_name>.py` file in agents directories
3. Fail on ambiguity (multiple files) or missing targets
4. Enforce single-class rule within modules unless class specified

### 5. ContextBuilder (Standardized Context Injection)
**Location**: `core/agents/core/services/context_builder.py`

**Purpose**: Injects standardized context into agent prompts using CrewAI-style patterns.

**Context Sections** (in order):
1. **Core Prompt**: Agent's base prompt template (unchanged)
2. **Operating Instructions**: Agent's goal and role
3. **User Request**: Current user input or workflow task
4. **Workflow Context**: Any workflow-specific context data
5. **Session Information**: Session ID and turn number
6. **Conversation History**: Full conversation history for context

**Smart Fallbacks**: Gracefully handles missing optional fields without breaking prompt construction.

### 6. Services Layer (Injected Dependencies)
**Location**: `core/agents/core/services/`

**InferenceService**: LLM calling with smart response objects
- Returns `InferenceResponse` objects that act like strings but preserve metadata
- Separates user-facing metadata from internal telemetry
- Supports chat, stream, and embed operations

**MemoryService**: Session history management
- Integrates with SessionManager for conversation persistence
- Provides both agent-specific and shared conversation history
- Automatic context injection for recent conversations

**PromptService**: Prompt building and composition
- Delegates to ContextBuilder for standardized context injection
- Supports custom prompt templates and dynamic context

**TelemetryService**: Structured logging and metrics
- Uses unified logging system for all telemetry events
- Captures agent execution metrics and performance data

---

## Agent Types and Organization

### 1. Master Agents
**Location**: `core/agents/master/`
**Purpose**: Core workflow agents with specialized behaviors
**Examples**: Designer, Coder, QA agents
**Characteristics**: Pre-built, tested, workflow-integrated

### 2. Generated Agents
**Location**: `core/agents/generated/`
**Purpose**: Dynamically created agents from workflow execution
**Characteristics**: Auto-generated code, version management, workflow-specific

### 3. Specialized Agents
**Location**: `core/agents/specialized/`
**Purpose**: Framework-specific integrations (e.g., AutoGen UserProxy)
**Characteristics**: External framework compatibility, specialized interfaces

### 4. Templates
**Location**: `core/agents/templates/`
**Purpose**: Standard patterns for creating new agents
**Examples**: Skeleton template, agent conversion template

---

## Data Flow and Execution

### 1. Agent Creation Flow
```
Workflow Config → Registry Resolution → Agent Class Loading → Instance Creation → Port Wrapping
```

**Registry Resolution**:
- Workflow provides agent name and optional module/class
- Registry resolves to exact file location
- Class loaded and validated
- Instance created with injected services
- **Port automatically created** based on engine configuration

### 2. Agent Execution Flow
```
Framework Request → Port Translation → Context Assembly → Prompt Composition → Brain Execution → Response Processing → Framework Translation
```

**Port Translation**:
- Framework sends request in its native format
- Port converts to internal `AgentMessage` or dict format
- Port determines execution mode (chat/stream/workflow)

**Context Assembly**:
- Input payload processed and validated
- Session history retrieved and injected (chat mode)
- Workflow context merged with agent context (workflow mode)
- Services injected into context

**Prompt Composition**:
- Agent's core prompt template retrieved
- ContextBuilder injects standardized context sections
- Final prompt assembled with all required information

**Brain Execution**:
- Agent's `_brain(ctx)` method called with full context
- Services available via `ctx["svc"]` dictionary
- Standardized output format enforced

### 3. Response Processing
```
Brain Output → Metadata Separation → User Payload → Storage → Framework Translation → Return
```

**Metadata Separation**:
- User-facing metadata extracted for response
- Internal telemetry separated for logging
- Response formatted for target framework

**Framework Translation**:
- Port converts internal response back to framework format
- Framework-specific metadata and structure applied
- Response returned in framework-native format

---

## Configuration and Integration

### 1. Workflow Integration
**Agent Node Configuration**:
- `name`: Agent identifier (must match registry)
- `module`: Optional module path override
- `class`: Optional class name override
- `config_type`: LLM configuration inheritance

**Configuration Inheritance**:
- Global → Workflow → Node precedence
- Agent-specific overrides respected
- LLM configuration merged intelligently

### 2. Service Configuration
**Required Services**:
- Inference service for LLM calling
- Memory service for conversation persistence
- Prompt service for context building
- Telemetry service for logging

**Service Injection**:
- All services injected via context
- No direct service instantiation in agents
- Services can be mocked for testing

### 3. LLM Integration
**Provider Support**:
- OpenAI, Anthropic, DeepSeek, Kimi, Ollama, Mock, Mistral
- Configuration inheritance from global settings
- Dynamic provider switching via workflow config

---

## Usage Patterns

### 1. Creating New Agents
**Template-Based Creation**:
- Use skeleton template from `core/agents/templates/`
- Implement only `_brain(ctx)` method
- Define core prompt template
- Register via workflow configuration

**Custom Agent Logic**:
- Business logic goes in `_brain()` method
- Access services via `ctx["svc"]`
- Return standardized output format
- No external dependencies or imports

### 2. Agent Testing
**Unit Testing**:
- Mock `ctx["svc"]` services
- Test `_brain()` method in isolation
- Validate output format compliance
- Test prompt composition logic

**Integration Testing**:
- Test with real service implementations
- Validate service injection patterns
- Test context building and assembly
- Verify metadata separation

### 3. Debugging and Troubleshooting
**Common Issues**:
- Missing service injection (check `ctx["svc"]`)
- Context building failures (validate input format)
- Registry resolution errors (check file paths)
- Prompt composition issues (validate template format)

**Debug Tools**:
- Telemetry service for execution metrics
- Context validation in ContextBuilder
- Registry listing for agent discovery
- Service availability checking

---

## System Benefits

### 1. Maintainability
- **Clear Separation**: Business logic vs infrastructure concerns
- **Service Injection**: Easy to mock and test
- **Standardized Patterns**: Consistent agent implementation
- **Minimal Dependencies**: Agents have no external imports

### 2. Testability
- **Isolated Logic**: Agent logic can be tested independently
- **Mockable Services**: All dependencies can be mocked
- **Standardized Output**: Predictable response formats
- **Context Validation**: Input validation at multiple levels

### 3. Extensibility
- **Plugin Architecture**: Easy to add new agent types
- **Service Extension**: New services can be injected
- **Framework Support**: Dual-mode execution support
- **Configuration Driven**: Behavior controlled via JSON

### 4. Performance
- **Lazy Loading**: Agents loaded only when needed
- **Workflow Caching**: Instance reuse within workflows
- **Efficient Context**: Smart context injection and caching
- **Streaming Support**: Real-time response streaming

---

## Known Limitations and Considerations

### 1. Strict Resolution Requirements
- **Exact File Matching**: Agent names must match filenames exactly
- **No Auto-Discovery**: All agents must be explicitly configured
- **Path Dependencies**: Agents must be in recognized directory structure

### 2. Service Dependency
- **Required Services**: All agents depend on injected services
- **No Fallbacks**: Missing services cause execution failures
- **Context Requirements**: Specific context structure required

### 3. Framework Integration
- **Port Requirements**: Agents must be wrapped in appropriate ports
- **Framework Lock-in**: Each framework requires specific port implementation
- **Translation Overhead**: Port layer adds complexity and potential performance cost

---

## Future Development

### 1. Planned Improvements
- **Enhanced Context Building**: More flexible context injection patterns
- **Service Discovery**: Automatic service availability detection
- **Performance Optimization**: Better caching and lazy loading
- **Framework Expansion**: Support for additional AI frameworks

### 2. Extension Points
- **Custom Services**: Framework for adding new service types
- **Context Providers**: Pluggable context building strategies
- **Agent Templates**: More specialized agent creation patterns
- **Integration Hooks**: Better external system integration

---

## Reference Information

### 1. File Locations
- **Core Infrastructure**: `core/agents/core/`
- **Registry System**: `core/agents/updated_registry/`
- **Port System**: `core/workflows/main/ports/`
- **Agent Implementations**: `core/agents/master/`, `core/agents/generated/`
- **Templates**: `core/agents/templates/`

### 2. Key Classes
- **BaseAgent**: `core/agents/core/infra/agno_base.py`
- **AgentExecutor**: `core/agents/core/executor/agent_executor.py`
- **SimpleAgentRegistry**: `core/agents/updated_registry/registry.py`
- **ContextBuilder**: `core/agents/core/services/context_builder.py`
- **BasePort**: `core/workflows/main/ports/base_port.py`
- **AutoGenPort**: `core/workflows/main/ports/autogen_port.py`
- **LangGraphPort**: `core/workflows/main/ports/langgraph_port.py`

### 3. Configuration Files
- **Global Agent Config**: `config/global_agents.json`
- **Workflow Configs**: `config/workflows/`
- **Engine Configs**: `config/engines/`

### 4. Related Systems
- **Workflow System**: See workflow documentation for execution patterns
- **Display System**: See display documentation for output handling
- **Memory System**: See memory documentation for persistence patterns
- **Logging System**: See logging documentation for telemetry patterns
- **Framework Integration**: See `AGENTS_FRAMEWORK_INTEGRATION.md` for detailed framework usage
