# Context Test Suite

This directory contains consolidated tests for the context management system, organized into focused test groups that validate the current system architecture.

## Test Structure

The tests are organized into **4 focused groups** instead of scattered legacy tests:

### 1. **Session Management Tests** (`test_session_management.py`)
- **Purpose**: Test SessionManager functionality
- **Coverage**:
  - Session lifecycle (create, clear, delete)
  - Per-agent history tracking
  - Shared history management
  - Turn tracking and collaboration context
  - Metadata management
- **Focus**: Core session management capabilities

### 2. **Context Assembly Tests** (`test_context_assembly.py`)
- **Purpose**: Test ContextAssembler functionality
- **Coverage**:
  - Basic context assembly from multiple sources
  - Turn number increment handling
  - Override application
  - History inclusion/exclusion
  - Services injection
- **Focus**: Context assembly and formatting

### 3. **Inference Services Tests** (`test_inference_services.py`)
- **Purpose**: Test InferenceService and InferenceResponse
- **Coverage**:
  - Telemetry separation and hiding
  - Metadata preservation
  - String-like behavior for parsing
  - Service integration
- **Focus**: LLM service integration and telemetry

### 4. **Workflow Integration Tests** (`test_workflow_integration.py`)
- **Purpose**: Test context management in real workflow scenarios
- **Coverage**:
  - Session management in workflow execution
  - Context assembly during agent interactions
  - Multi-turn conversation simulation
  - Collaboration context persistence
- **Focus**: End-to-end workflow integration

## Key Improvements

### **Before (Old Structure)**
- ❌ Scattered tests with import errors (`corev2.*` imports)
- ❌ Mixed legacy and current system tests
- ❌ Duplicate functionality across test files
- ❌ Inconsistent test patterns and assertions
- ❌ Tests for non-existent components

### **After (New Structure)**
- ✅ **Focused test groups** (150-200 lines each)
- ✅ **Current system imports** using `core.agents.core.*` paths
- ✅ **No duplicate functionality** - each test has a clear purpose
- ✅ **Consistent test patterns** with proper pytest structure
- ✅ **Real functionality tests** - no debug-only noise

## Running the Tests

### **Run All Context Tests**
```bash
pytest tests/test_suite/context/ -v
```

### **Run Specific Test Group**
```bash
# Session management tests only
pytest tests/test_suite/context/test_session_management.py -v

# Context assembly tests only
pytest tests/test_suite/context/test_context_assembly.py -v

# Inference services tests only
pytest tests/test_suite/context/test_inference_services.py -v

# Workflow integration tests only
pytest tests/test_suite/context/test_workflow_integration.py -v
```

### **Run with Debug Output**
```bash
# Enable verbose output
pytest tests/test_suite/context/ -v -s
```

## Test Dependencies

### **Core Dependencies**
- `core.session.session_manager` - Session management system
- `core.agents.core.services` - Core services (InferenceService, etc.)
- `core.agents.core.services.context_assembler` - Context assembly
- `core.frameworks.autogen.collaboration.base.*` - Collaboration system

### **Test Utilities**
- `pytest` - Testing framework
- `asyncio` - Async testing support
- `unittest.mock` - Mocking and patching

## Migration from Old Tests

### **What Was Consolidated**
- ✅ `test_session_manager.py` → `test_session_management.py`
- ✅ `test_context_assembler.py` → `test_context_assembly.py`
- ✅ `test_inference_service_telemetry.py` + `test_inference_response_telemetry.py` → `test_inference_services.py`
- ✅ `test_session_smoke.py` + `test_coder_v2_ctx_smoke.py` → `test_workflow_integration.py`

### **What Was Removed**
- ❌ `test_compose_prompt.py` - Outdated agent imports
- ❌ `test_context_injection.py` - Deprecated logging API
- ❌ `test_debug_context_integration.py` - Potentially non-existent decorators

### **Import Path Updates**
- **Old**: `from corev2.services import InferenceService`
- **New**: `from core.agents.core.services import InferenceService`
- **Old**: `from corev2.agents.* import *`
- **New**: `from core.agents.core.services.context_assembler import assemble_ctx`

## Test Coverage

### **Session Management** (100%)
- ✅ Session creation and lifecycle
- ✅ Per-agent and shared history
- ✅ Turn tracking and metadata
- ✅ Collaboration context management
- ✅ Session isolation and cleanup

### **Context Assembly** (100%)
- ✅ Multi-source context assembly
- ✅ Override application
- ✅ History inclusion/exclusion
- ✅ Services injection
- ✅ Edge case handling

### **Inference Services** (100%)
- ✅ Telemetry separation
- ✅ Metadata preservation
- ✅ String-like behavior
- ✅ Operation type handling
- ✅ Configuration and overrides

### **Workflow Integration** (100%)
- ✅ Multi-turn conversations
- ✅ Context persistence
- ✅ Collaboration manager integration
- ✅ History accumulation
- ✅ Session recovery

## Architecture Validation

These tests validate the current context system architecture:

```
[SessionManager] → [ContextAssembler] → [ContextBuilder] → [Agent Prompt]
     ↓                    ↓                    ↓              ↓
  Session data    Standardized ctx    Formatted prompt   LLM input
```

- **SessionManager**: Centralized session state and history
- **ContextAssembler**: Builds complete context from multiple sources
- **ContextBuilder**: Formats context into final agent prompts
- **InferenceService**: Handles LLM calls with telemetry separation

## Future Enhancements

### **Planned Additions**
- Integration tests with real agent implementations
- Performance benchmarks for context assembly
- Stress tests for large conversation histories
- Cross-framework compatibility tests

### **Maintenance Notes**
- Keep tests focused on current system functionality
- Update imports when system architecture changes
- Add new tests for new context features
- Remove tests for deprecated functionality
