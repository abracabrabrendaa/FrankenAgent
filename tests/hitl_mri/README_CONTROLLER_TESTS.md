# Controller HITL Contract Tests

These tests prove whether your controller is auto-resuming by testing the exact contract between your controller and LangGraph.

## What These Tests Prove

**Test 1** (`test_run_does_not_autoresume`): If this fails, your controller is the culprit (auto-resuming).

**Test 2** (`test_resume_only_after_pending_and_with_command_resume`): Ensures the correct resume path works.

**Test 3** (`test_resume_without_pending_is_error`): Prevents sloppy controllers that resume without state.

## How to Run

### 1. Test the Reference Implementation First

```bash
# This should pass - it proves our test framework works
pytest tests/hitl_mri/test_reference_controller.py -v
```

### 2. Test Your Actual Controller

```bash
# This will show if your controller auto-resumes
pytest tests/hitl_mri/test_controller_hitl_contract.py -v
```

## What the Tests Look For

### ✅ Correct Behavior (No Auto-Resume)
```
1. Controller calls app.ainvoke(inputs) once
2. Gets __interrupt__ result
3. Returns PAUSED status
4. Does NOT call app.ainvoke(Command(resume=...))
```

### ❌ Auto-Resume Behavior (The Problem)
```
1. Controller calls app.ainvoke(inputs) once
2. Gets __interrupt__ result
3. ❌ WRONG: Calls app.ainvoke(Command(resume=...) automatically
4. Returns final result instead of PAUSED
```

## If Test 1 Fails

Your controller is auto-resuming. Look for:

1. **Multiple `ainvoke` calls** in `run_workflow`
2. **Automatic resume logic** that triggers on interrupt
3. **Missing interrupt handling** that stores state and returns PAUSED

## If Test 1 Passes

The auto-resuming is happening elsewhere:
- LangGraph internals
- Workflow node logic
- External systems

## Files Created

- `tests/helpers/app_spy.py` - Minimal app spy for recording calls
- `tests/hitl_mri/test_controller_hitl_contract.py` - Tests your actual controller
- `tests/hitl_mri/reference_controller.py` - Correct implementation for comparison
- `tests/hitl_mri/test_reference_controller.py` - Verifies test framework works

## Key Assertions

```python
# Test 1: No auto-resume
assert len(app.calls) == 1  # Only one call
assert not isinstance(arg, Command)  # Not a resume command

# Test 2: Correct resume
assert len(app.calls) == 2  # Two calls total
assert isinstance(arg2, Command)  # Second call is resume command

# Test 3: No invalid resume
assert len(app.calls) == 0  # No calls for invalid resume
```

## Next Steps

1. **Run the tests** against your controller
2. **If Test 1 fails**: Fix auto-resume logic in your controller
3. **If Test 1 passes**: The issue is elsewhere in your system
4. **Use the reference implementation** as a guide for correct behavior

## Why This Approach Works

- **No prints needed**: We spy on actual `ainvoke` calls
- **Proves causality**: Shows exactly what your controller is doing
- **Isolates the layer**: Tests only controller behavior, not LangGraph internals
- **Deterministic**: Same inputs always produce same results
