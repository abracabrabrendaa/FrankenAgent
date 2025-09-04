# Agents Framework Integration Guide

**Last Updated**: 2025-01-27  
**Purpose**: Concise guide to using agents in different frameworks with core implementation patterns

---

## Related Documents
- **Current Implementation**: See `AGENTS_SYSTEM_CURRENT.md` for system architecture
- **Component Usage**: See `COMPONENT_USAGE_GUIDE.md` for implementation patterns

---

## Overview

The agents system provides **framework-agnostic agents** that work across AutoGen (chat) and LangGraph (workflows) through the **port system**.

### Key Concepts
- **Port System**: Mandatory translation layer between agents and frameworks
- **Dual-Mode Execution**: Same agent works in chat and workflow modes
- **Automatic Port Creation**: WorkflowExecutor creates appropriate ports based on engine configuration

---

## Port System Architecture

### Port Layer Overview
```
Framework (AutoGen/LangGraph) → Port (AutoGenPort/LangGraphPort) → AgentExecutor → BaseAgent
```

**Port Responsibilities**:
1. **Framework Translation**: Convert between framework and internal formats
2. **Message Routing**: Handle framework-specific message types
3. **State Management**: Maintain framework-specific state and lifecycle

### Port Types

#### AutoGenPort
**Purpose**: AutoGen chat integration with streaming support
**Key Methods**: `on_messages()`, `on_messages_stream()`, `execute()`

#### LangGraphPort
**Purpose**: LangGraph workflow execution with state management
**Key Methods**: `execute()`, `__call__()`, `run()`

---

## Framework Integration Patterns

### AutoGen Integration

#### Configuration
```json
{
  "engine": "autogen",
  "pattern": "round_robin",
  "mode": "chat",
  "agents": {
    "agent_name": {"provider": "deepseek", "model": "deepseek-chat"}
  }
}
```

#### Execution Flow
1. AutoGen sends `TextMessage` to port
2. Port converts to internal `AgentMessage`
3. Executor routes to chat mode
4. Context assembled with session management
5. Agent executes via `_brain(ctx)`
6. Response converted back to AutoGen format

#### Context Assembly (Chat Mode)
```python
ctx = {
    "user_text": "User input",
    "input": {"content": "User input"},
    "meta": {
        "mode": "chat",
        "session_id": "session_123",
        "turn_number": 1,
        "history": ["Previous messages..."],
        "role": "agent_role",
        "goal": "agent_goal"
    },
    "svc": {inference, memory, prompt, telemetry}
}
```

### LangGraph Integration

#### Configuration
```json
{
  "engine": "langgraph",
  "nodes": [
    {
      "name": "agent_node",
      "node_type": "agent",
      "agent": {"name": "agent_name"},
      "inputs": ["input_field"],
      "outputs": ["output_field"]
    }
  ]
}
```

#### Execution Flow
1. LangGraph calls port's `execute()` method
2. Port delegates to executor in workflow mode
3. Context assembled with workflow state
4. Agent executes via `_brain(ctx)`
5. Response returned as dict for workflow state

#### Context Assembly (Workflow Mode)
```python
ctx = {
    "input": {"structured_field": "value"},
    "meta": {
        "mode": "workflow",
        "role": "agent_role",
        "goal": "agent_goal",
        "workflow_context": {"iteration": 1}
    },
    "state": {"workflow_state": "data"},
    "svc": {inference, memory, prompt, telemetry}
}
```

---

## Port Creation and Management

### Automatic Port Creation
```python
# AutoGen workflow
if config.engine == "autogen":
    mode = getattr(config, 'mode', 'chat')
    executor, _ = self._create_agent_with_services(agent_name, runtime_cfg, config, None)
    port = AutoGenPort(executor, mode=mode)
    agents[agent_name] = port

# LangGraph workflow  
else:
    executor, _ = self._create_agent_with_services(agent_name, runtime_cfg, config, None)
    port = LangGraphPort(executor)
    agents[agent_name] = port
```

### Engine Configuration
```yaml
# config/engines/autogen.yaml
port:
  type: "autogen"
  class_name: "AutoGenPort"
  config:
    mode_field: "mode"
    default_mode: "chat"

# config/engines/langgraph.yaml  
port:
  type: "langgraph"
  class_name: "LangGraphPort"
  config: {}
```

---

## Framework-Specific Features

### AutoGen Features
- **Streaming Support**: Real-time token streaming via `on_messages_stream()`
- **Chat Patterns**: Round-robin, sequential, selector collaboration patterns
- **Session Management**: Automatic session and turn tracking
- **Message History**: Conversation history injection

### LangGraph Features
- **State Management**: Automatic checkpointing and resumption
- **Conditional Edges**: Dynamic workflow routing based on agent outputs
- **Parallel Execution**: Support for parallel node execution
- **Node Types**: Agent, tool, router, and HITL nodes

---

## Context Differences

### Chat Mode (AutoGen)
- **Session Management**: Session ID and turn numbers
- **Conversation History**: Full message history
- **Interactive Context**: Real-time conversation flow
- **Streaming Support**: Real-time response generation

### Workflow Mode (LangGraph)
- **Structured Inputs**: Workflow-defined input fields
- **State Management**: Persistent workflow and agent state
- **Workflow Context**: Iteration, phase, and workflow metadata
- **Batch Execution**: Non-interactive workflow execution

---

## Migration Between Frameworks

### Configuration Changes Only
**AutoGen → LangGraph**:
```json
// Before
{"engine": "autogen", "pattern": "round_robin", "agents": {"agent_name": {}}}

// After  
{"engine": "langgraph", "nodes": [{"name": "agent_node", "node_type": "agent", "agent": {"name": "agent_name"}}]}
```

**LangGraph → AutoGen**:
```json
// Before
{"engine": "langgraph", "nodes": [{"name": "agent_node", "node_type": "agent"}]}

// After
{"engine": "autogen", "pattern": "sequential", "agents": {"agent_name": {}}}
```

**Code Changes**: None required - same agent code works in both frameworks

---

## Best Practices

### Agent Design
1. **Framework Agnostic**: Write agents that work in any framework
2. **Context Usage**: Use `ctx["svc"]` for all external dependencies
3. **Output Format**: Return standardized dict with `reply`, `metadata`, `artifacts`
4. **State Management**: Store persistent data in `ctx["state"]`

### Configuration
1. **Engine Specification**: Always specify `engine` in workflow config
2. **Pattern Selection**: Choose appropriate collaboration pattern for AutoGen
3. **Mode Configuration**: Set `mode` for AutoGen workflows (chat/stream)
4. **Node Structure**: Use proper node structure for LangGraph workflows

---

## Troubleshooting

### Common Issues
- **Port Creation Failures**: Check engine configuration and port class existence
- **Context Assembly Issues**: Verify service injection in `ctx["svc"]`
- **Framework Compatibility**: Ensure agent follows framework-agnostic patterns

### Debug Tools
- **Port Logging**: Enable port-level logging for framework interactions
- **Context Inspection**: Log assembled context in both frameworks
- **Service Validation**: Verify service injection in port creation

---

## Reference Information

### Port System Files
- **Base Port**: `core/workflows/main/ports/base_port.py`
- **AutoGen Port**: `core/workflows/main/ports/autogen_port.py`
- **LangGraph Port**: `core/workflows/main/ports/langgraph_port.py`
- **Port Factory**: `core/workflows/main/ports/factory.py`

### Engine Configuration Files
- **AutoGen Engine**: `config/engines/autogen.yaml`
- **LangGraph Engine**: `config/engines/langgraph.yaml`

---

## Conclusion

The port system provides a clean way to use the same agents across different frameworks. Key points:

1. **Ports are mandatory** - not optional wrappers
2. **Same agent code** works in both frameworks
3. **Configuration changes only** when switching frameworks
4. **Context automatically adapts** to framework requirements

The dual-mode architecture makes agents truly framework-agnostic while leveraging each framework's strengths.
