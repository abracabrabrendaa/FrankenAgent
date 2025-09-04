# AutoGen Test Suite

This directory contains a clean, organized test suite for the AutoGen compatibility layer that wraps your current collaboration system.

## Test Structure

The tests are organized into **3 focused groups** instead of monolithic test files:

### 1. **Core Streaming Tests** (`test_core_streaming.py`)
- **Purpose**: Test essential streaming functionality
- **Coverage**:
  - Basic token streaming with CMRunner
  - Cancellation handling and token leakage prevention
  - Multi-agent streaming in round-robin patterns
  - Agent container streaming integration
- **Focus**: Core streaming capabilities without debug noise

### 2. **Pattern Integration Tests** (`test_pattern_integration.py`)
- **Purpose**: Test collaboration pattern functionality
- **Coverage**:
  - Round-robin pattern behavior
  - Selector pattern with AI-powered selection
  - Swarm pattern with handoff logic
  - Pattern configuration and state management
  - Pattern factory functions
- **Focus**: Pattern implementations and integration

### 3. **System Validation Tests** (`test_system_validation.py`)
- **Purpose**: Test end-to-end system functionality
- **Coverage**:
  - CMRunner integration with collaboration system
  - EnhancedCollaborationManager setup and operation
  - Message routing and agent container integration
  - Session management and state persistence
  - Error handling and edge cases
- **Focus**: Complete system integration and validation

## Key Improvements

### **Before (Old Structure)**
- ❌ Monolithic test files (400+ lines each)
- ❌ Duplicate debug tests scattered across files
- ❌ Mixed legacy and current system imports
- ❌ Debug-only tests mixed with real functionality tests
- ❌ Inconsistent test patterns and assertions

### **After (New Structure)**
- ✅ **Focused test groups** (150-200 lines each)
- ✅ **No duplicate functionality** - each test has a clear purpose
- ✅ **Consistent import paths** using current system architecture
- ✅ **Real functionality tests** - no debug-only noise
- ✅ **Clear test organization** by functionality area

## Running the Tests

### **Run All AutoGen Tests**
```bash
pytest tests/test_suite/autogen/ -v
```

### **Run Specific Test Group**
```bash
# Core streaming tests only
pytest tests/test_suite/autogen/test_core_streaming.py -v

# Pattern integration tests only
pytest tests/test_suite/autogen/test_pattern_integration.py -v

# System validation tests only
pytest tests/test_suite/autogen/test_system_validation.py -v
```

### **Run with Debug Output**
```bash
# Enable streaming for tests
ENABLE_STREAMING=1 pytest tests/test_suite/autogen/ -v -s
```

## Test Dependencies

### **Required Environment Variables**
- `ENABLE_STREAMING=1` - Enables streaming functionality in tests

### **Core Dependencies**
- `core.frameworks.autogen.collaboration.*` - Collaboration system
- `core.frameworks.autogen.core.runner` - CMRunner implementation
- `core.frameworks.autogen.base.*` - Base classes and utilities

### **Test Utilities**
- `pytest` - Testing framework
- `asyncio` - Async testing support
- `unittest.mock` - Mocking and patching

## Migration from Old Tests

### **What Was Removed**
- ❌ `test_cmrunner_cancellation_debug.py` - Debug-specific test
- ❌ `test_cancellation_debug.py` - Duplicate cancellation test
- ❌ `test_stream_round_robin_real.py` - Monolithic test file
- ❌ Debug-only tests and print statements
- ❌ Legacy import paths and deprecated components

### **What Was Consolidated**
- ✅ **Cancellation tests** → Integrated into `test_core_streaming.py`
- ✅ **Streaming tests** → Consolidated into `test_core_streaming.py`
- ✅ **Pattern tests** → Consolidated into `test_pattern_integration.py`
- ✅ **Integration tests** → Consolidated into `test_system_validation.py`

### **What Was Improved**
- ✅ **Import paths** → Updated to use current system architecture
- ✅ **Test organization** → Logical grouping by functionality
- ✅ **Test quality** → Focused, maintainable tests
- ✅ **Documentation** → Clear purpose and coverage for each test

## Test Philosophy

### **Principles**
1. **Focused Testing** - Each test file has a single, clear responsibility
2. **No Duplication** - Each test case tests unique functionality
3. **Real Functionality** - Tests actual system behavior, not debug scenarios
4. **Maintainable** - Tests are easy to understand and modify
5. **Current System** - Tests use current architecture, not legacy components

### **Test Design**
- **Setup** → Clear test setup with minimal dependencies
- **Execution** → Test the actual functionality
- **Verification** → Assert expected behavior and state changes
- **Cleanup** → Minimal cleanup required (tests are stateless)

## Future Enhancements

### **Planned Improvements**
1. **Performance Tests** - Add benchmarks for streaming performance
2. **Stress Tests** - Test system behavior under load
3. **Integration Tests** - Test with real LLM providers
4. **Configuration Tests** - Test various configuration combinations

### **Maintenance**
- **Regular Review** - Review test coverage quarterly
- **Update Imports** - Keep imports aligned with system changes
- **Add Tests** - Add tests for new functionality
- **Remove Tests** - Remove tests for deprecated functionality

## Contributing

When adding new tests:

1. **Choose the Right Group** - Add to existing group or create new focused group
2. **Follow Patterns** - Use existing test patterns and conventions
3. **Test Real Functionality** - Don't add debug-only tests
4. **Keep Focused** - Each test should have a single, clear purpose
5. **Update Documentation** - Update this README when adding new test groups
