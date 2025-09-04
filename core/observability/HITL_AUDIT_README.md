# HITL Surgical Audit & Guard Kit

**Definitive tracing of who is causing extra pauses in your HITL workflows**

---

## Problem

Your tests are green but "real" runs still re-pause. You're fighting something outside LangGraph's unit path:
- **Retries** (UI double-click, HTTP retry, queue redelivery)
- **Duplicate resumes** (same interrupt processed multiple times)
- **Second invocation paths** (different code paths using `.invoke` vs `.astream`)
- **Graph routing issues** (nodes re-entered after completion)

**Stop guessing** - instrument the **actual execution path** and enforce invariants.

---

## What This Kit Does

This surgical, production-safe audit + guard kit provides:

1. **Execution audit middleware** - Records every app call, resume token, and node transition
2. **Resume-token protocol** - Prevents duplicate/late resumes with cryptographic nonces
3. **Node-level re-entry detector** - One-line tripwires to catch unexpected node re-execution
4. **Single-flight guard** - Prevents concurrent runs per thread (Redis + local fallback)
5. **Route audit** - Tracks node execution order and interrupt timing
6. **Production assertions** - Fail loudly in staging if invariants are violated

---

## Quick Start

### 1. Drop in the audit system

```python
# Your existing workflow runner
from core.controllers.hitl_controller import run_workflow, resume_workflow

# Now use these instead of direct app.ainvoke calls
result = await run_workflow(app, thread_id, inputs)
if result["status"] == "PAUSED":
    # Handle HITL pause
    interrupt = result["interrupt"]
    # ... human interaction ...
    
    # Resume with the token from the interrupt
    resume_result = await resume_workflow(app, thread_id, {
        "user_decision": "approve",
        "_resume_token": interrupt["_resume_token"]
    })
```

### 2. Add re-entry detection to HITL nodes

```python
# In your qa_hitl function, add this ONE LINE at the top:
from core.tools.utilities.hitl_reentry_detector import detect_reentry

async def qa_hitl(state, config=None, runtime=None):
    # TRIPWIRE: Detect if this node is re-entered after completion
    await detect_reentry(state, "qa_hitl")
    
    # ... your existing HITL logic ...
    
    # Mark completion when done
    from core.tools.utilities.hitl_reentry_detector import mark_hitl_completed
    mark_hitl_completed(state, "qa_hitl")
    
    return {"decision": "approve"}
```

### 3. Enable route auditing (optional)

```python
# The event bridge automatically tracks node execution when thread_id is available
# No additional code needed - just ensure your workflow passes thread_id in config
```

---

## What to Look For in Your Logs

### 🚨 Smoking Guns (Fix These)

| Event | Meaning | Fix |
|-------|---------|------|
| `HITL_REENTRY_AFTER_COMPLETED` | Node re-entered after completion | Fix **graph edges** - don't target qa_hitl on APPROVE |
| `INTERRUPT_RAISED` twice without `RESUME_REQUEST` | Graph routing or node double-call | Fix **node logic** or **edge conditions** |
| `RESUME_TOKEN_MISMATCH` | Wrong or expired token | Check **UI retry logic** or **token handling** |

### ⚠️ Warning Signs (Investigate)

| Event | Meaning | Investigation |
|-------|---------|---------------|
| `CONCURRENT_CALL_BLOCKED` | Two run/resume calls in parallel | Check for **UI double-clicks** or **HTTP retries** |
| `RESUME_NO_PENDING` | Resume without pending interrupt | Check **workflow state management** |
| Multiple `HITL_INTERRUPT_RAISED` | Multiple interrupts in one run | Check **node interrupt logic** |

### ✅ Normal Operation

| Event | Meaning |
|-------|---------|
| `RUN_START` → `HITL_INTERRUPT_RAISED` → `RESUME_REQUEST` → `RESUME_COMPLETE` | Clean HITL flow |
| `HITL_PENDING_SET` → `HITL_PENDING_CONSUME` | Token consumed correctly |

---

## Integration Patterns

### Pattern 1: Replace Direct App Calls

**Before:**
```python
# Direct LangGraph calls - no audit trail
out = await app.ainvoke(inputs, config={"configurable": {"thread_id": thread_id}})
```

**After:**
```python
# Audited calls with resume token protection
from core.controllers.hitl_controller import run_workflow

result = await run_workflow(app, thread_id, inputs)
if result["status"] == "PAUSED":
    # Handle HITL with token
    token = result["interrupt"]["_resume_token"]
    # ... human interaction ...
    
    resume_result = await resume_workflow(app, thread_id, {
        "decision": "approve",
        "_resume_token": token
    })
```

### Pattern 2: Add Re-Entry Detection

**Before:**
```python
async def qa_hitl(state, config=None, runtime=None):
    # No protection against re-entry
    if state.get("_hitl_seen"):
        return {"decision": "already_processed"}
    # ... HITL logic ...
```

**After:**
```python
from core.tools.utilities.hitl_reentry_detector import detect_reentry, mark_hitl_completed

async def qa_hitl(state, config=None, runtime=None):
    # TRIPWIRE: Detect re-entry after completion
    await detect_reentry(state, "qa_hitl")
    
    # ... HITL logic ...
    
    # Mark completion
    mark_hitl_completed(state, "qa_hitl")
    return {"decision": "approve"}
```

### Pattern 3: Production Redis Integration

```python
import redis.asyncio as redis
from core.observability.hitl_audit import HitlAudit, set_hitl_audit
from core.controllers.locks import LockManager, set_lock_manager

# Initialize Redis clients
redis_client = redis.Redis(host='localhost', port=6379, db=0)

# Set production audit system
production_audit = HitlAudit(store=RedisStore(redis_client))
set_hitl_audit(production_audit)

# Set production lock system
production_locks = LockManager(redis=redis_client)
set_lock_manager(production_locks)
```

---

## Debugging Workflows

### 1. Get Complete Audit Trail

```python
from core.controllers.hitl_controller import get_audit_trail

trail = await get_audit_trail("your-thread-id")
print(f"Events: {trail['events']}")
print(f"Pending: {trail['pending_state']}")
```

### 2. Check for Specific Patterns

```python
events = trail.get("events", [])

# Look for re-entry
reentry = [e for e in events if "HITL_REENTRY_AFTER_COMPLETED" in e.get("event", "")]
if reentry:
    print("SMOKING GUN: Node re-entry detected!")

# Look for duplicate interrupts
interrupts = [e for e in events if "INTERRUPT_RAISED" in e.get("event", "")]
if len(interrupts) > 1:
    print(f"Multiple interrupts: {len(interrupts)}")
```

### 3. Production Assertions

```python
# Add this in staging to fail loudly on invariant violations
from core.observability.hitl_audit import get_hitl_audit

audit = get_hitl_audit()
await audit.assert_no_pending_on_done(thread_id)
```

---

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Your App      │    │  HITL Controller │    │  HitlAudit      │
│                 │───▶│                  │───▶│                 │
│ - run_workflow  │    │ - Token Gen      │    │ - Event Logging │
│ - resume_workflow│   │ - Token Validate │    │ - State Tracking│
└─────────────────┘    │ - Single-Flight  │    └─────────────────┘
                       └──────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │  LockManager     │
                       │                  │
                       │ - Redis SETNX    │
                       │ - Local Fallback │
                       └──────────────────┘
```

---

## Production Deployment

### 1. Environment Variables

```bash
# Enable HITL audit system
ENABLE_HITL_AUDIT=true

# Redis configuration (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Audit retention
HITL_AUDIT_TTL=86400  # 24 hours
```

### 2. Monitoring

```python
# Check audit system health
from core.observability.hitl_audit import get_hitl_audit
from core.controllers.locks import get_lock_manager

audit = get_hitl_audit()
locks = get_lock_manager()

# Health checks
audit_healthy = await audit.store.get("health_check")
locks_healthy = locks.get_lock_info()
```

### 3. Alerting

Set up alerts for:
- `HITL_REENTRY_AFTER_COMPLETED` - Critical (graph routing issue)
- `RESUME_TOKEN_MISMATCH` - Warning (UI retry issue)
- `CONCURRENT_CALL_BLOCKED` - Info (load balancing working)

---

## Troubleshooting

### Common Issues

1. **"No module named 'core.observability.hitl_audit'"**
   - Ensure the audit modules are in your Python path
   - Check import paths match your project structure

2. **"Redis connection failed"**
   - Falls back to local locks automatically
   - Check Redis configuration and connectivity

3. **"Lock acquisition failed"**
   - Check if workflow is already running
   - Verify thread_id uniqueness

### Performance Impact

- **Memory**: ~1KB per thread (events + state)
- **CPU**: <1ms per event (async logging)
- **Network**: Redis calls only when using Redis store
- **Storage**: Configurable TTL (default 24 hours)

---

## Next Steps

1. **Deploy the audit system** to your staging environment
2. **Add re-entry detection** to your HITL nodes
3. **Run a problematic workflow** and check the audit trail
4. **Look for the smoking gun** in the logs
5. **Fix the root cause** (graph edges, node logic, UI retries)

The audit system will show you **exactly** what's happening in your real execution paths, eliminating guesswork and providing definitive traces of who is causing the extra pauses.

---

## Support

- **Code**: See `core/controllers/hitl_integration_example.py` for working examples
- **Debugging**: Use `get_audit_trail()` to inspect execution history
- **Production**: Enable Redis for persistence across process restarts

**Remember**: This is surgical instrumentation - it won't change your workflow behavior, only expose what's already happening.
