# HITL Smoking-Gun Audit Tests

These two tests provide **conclusive proof** of where the "pause → approve → pause again" behavior comes from in your HITL system.

## Test 1: `test_09_hitl_reentry_audit.py` - Interrupt Count Audit

**What it does:** Instruments the `interrupt()` function and `qa_hitl` node entry to count exactly how many times `interrupt()` is called and by which node.

**What it proves:** 
- If `len(audit_calls) == 1`: Your node is truly resume-safe in isolation
- If `len(audit_calls) > 1`: Something in your graph caused `qa_hitl` to call `interrupt()` again after resume

**How it works:**
1. Wraps `langgraph.types.interrupt` to count every call
2. Counts how many times `qa_hitl` is entered
3. Runs: `qa_hitl (interrupt) → resume → next → end`
4. Asserts: `len(audit_calls) == 1` (no re-interruption)

## Test 2: `test_10_graph_stream_route.py` - Route Assertion

**What it does:** Uses streaming to assert the execution order and ensure the route never returns to HITL after APPROVE.

**What it proves:**
- If `qa_hitl` appears in `seen_after`: Your graph wiring is re-scheduling `qa_hitl` on the APPROVE path
- If `qa_hitl` NOT in `seen_after`: The route is correct, issue is elsewhere

**How it works:**
1. Streams until interrupt: `... → qa_hitl (interrupt)`
2. Resumes with APPROVE: `resume → next → end`
3. Asserts: `"qa_hitl" not in seen_after` (no re-routing)

## Running the Tests

```bash
# Activate your virtual environment first
source venv/scripts/activate

# Run the smoking-gun tests
pytest tests/hitl_mri/test_09_hitl_reentry_audit.py -v
pytest tests/hitl_mri/test_10_graph_stream_route.py -v
```

## Interpreting Results

### Scenario A: Both tests PASS
- Your HITL node and controller are working correctly
- The extra pause in your E2E workflow comes from **workflow wiring**, not the node
- Look for: routing logic, post-processing nodes, or workflow builder issues

### Scenario B: Test 1 FAILS (`len(audit_calls) > 1`)
- Your node is calling `interrupt()` multiple times
- The issue is in the **node implementation** or **controller logic**
- Look for: missing completion state, improper resume handling

### Scenario C: Test 2 FAILS (`qa_hitl` in `seen_after`)
- Your graph is **re-scheduling** `qa_hitl` after APPROVE
- The issue is in **workflow routing** or **graph construction**
- Look for: conditional edges, post-processing loops, or builder logic

## The Clean Fix (if needed)

Even if your node is already "idempotent," the safest guard is **per-node completion**:

```python
# On first interrupt
state["_hitl_meta"][node_name] = {
    "completed": False, 
    "calls": 1, 
    "ticket": "<uuid>"
}

# On resume
state["_hitl_meta"][node_name]["completed"] = True

# On re-entry
if state["_hitl_meta"][node_name]["completed"]:
    # Do NOT call interrupt(); just pass state through
    return state
```

This makes the node **monotonic** and immune to re-scheduling, regardless of how many times the graph tries to enter it.

## Why This is the Real "Smoking Gun"

- **Test 1** attributes *every* `interrupt()` call to a node and counts them
- **Test 2** proves the **route** after APPROVE never returns to HITL
- If they pass against your tiny graph but fail against your builder-generated graph, you've isolated it to **workflow wiring**

Run these tests first. They will tell you exactly where the extra pause is coming from.
