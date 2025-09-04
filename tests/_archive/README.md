# Archived Tests

This directory contains tests that were removed during the two-tier test simplification.

## Restoration

To restore any archived test:
1. Copy the test file back to its original location
2. Add it to the appropriate test list (`predeploy.list` or `debug.list`)
3. Update dependencies if needed

## Archived Categories

### Debug Utilities (Non-tests)
- `debug/debug_*.py` - Development debugging utilities, not actual tests
- `helpers/sitecustomize.py` - Development helper, not test code

### Legacy HITL v1 Implementation  
- `HITL/old/test_hitl_adapter_*.py` - Replaced by v2 implementation
- `HITL/old/test_hitl_*.py` - Legacy HITL framework tests

### Stress Testing
- `stress/test_stress_test_setup.py` - Not appropriate for CI/daily testing

### Redundant Test Coverage
Tests that duplicated coverage provided by other tests:
- Multiple summary sink tests consolidated into core validation
- Duplicate streaming tests merged into essential coverage
- Overlapping loader validation tests unified

## Rationale for Archival

Each archived test falls into one of these categories:
1. **Debug utility** - Not an actual test, development tool
2. **Legacy implementation** - Superseded by newer version
3. **Redundant coverage** - Same functionality tested elsewhere  
4. **Stress/performance** - Not suitable for daily CI runs
5. **Flaky/timing** - Moved to debug suite due to reliability issues

Tests were archived rather than deleted to preserve institutional knowledge and enable easy restoration if needed.
