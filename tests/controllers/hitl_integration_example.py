#!/usr/bin/env python3
"""
HITL Integration Example - Demonstrates the surgical audit and guard kit
"""

import asyncio
import secrets
import os
from typing import Dict, Any, Optional, List
from core.observability.hitl_audit import get_hitl_audit
from tests.controllers.locks import get_lock_manager
from tests.controllers.hitl_controller import run_workflow, resume_workflow, get_audit_trail
from core.tools.utilities.hitl_reentry_detector import detect_reentry, mark_hitl_completed


async def example_hitl_node(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
    """
    Example HITL node with re-entry detection.
    
    Add this one line at the top of your HITL functions:
    """
    # TRIPWIRE: Detect if this node is re-entered after completion
    await detect_reentry(state, "example_hitl_node")
    
    # Your existing HITL logic here
    # ... 
    
    # When HITL completes successfully, mark it
    mark_hitl_completed(state, "example_hitl_node")
    
    return {"status": "approved", "user_decision": "continue"}


async def example_workflow_execution():
    """Example of using the surgical audit system"""
    
    # 1. Get audit and lock manager instances
    audit = get_hitl_audit()
    lock_manager = get_lock_manager()
    
    # 2. Simulate workflow execution
    thread_id = "example-workflow-123"
    
    # This would be your actual LangGraph app
    class MockApp:
        def __init__(self, simulate_hitl=False):
            self.simulate_hitl = simulate_hitl
            self.call_count = 0
        
        async def ainvoke(self, inputs, config=None):
            self.call_count += 1
            
            if self.simulate_hitl and self.call_count == 1:
                # Simulate HITL interrupt on first call
                return {"__interrupt__": [type("Interrupt", (), {"value": {"reason": "human_review_needed"}})()]}
            else:
                # Simulate completion
                return {"result": "mock", "status": "completed"}
    
    # Test normal completion
    print("=== Testing Normal Workflow Completion ===")
    mock_app = MockApp(simulate_hitl=False)
    result = await run_workflow(mock_app, thread_id, {"input": "test"})
    print(f"Workflow result: {result}")
    
    # Test HITL interrupt and resume
    print("\n=== Testing HITL Interrupt and Resume ===")
    thread_id_2 = "example-workflow-hitl-456"
    mock_app_hitl = MockApp(simulate_hitl=True)
    
    # First call - should interrupt
    result = await run_workflow(mock_app_hitl, thread_id_2, {"input": "test"})
    print(f"Initial workflow result: {result}")
    
    if result["status"] == "PAUSED":
        # Resume the workflow
        interrupt = result["interrupt"]
        resume_result = await resume_workflow(mock_app_hitl, thread_id_2, {
            "user_decision": "approve",
            "_resume_token": interrupt["_resume_token"]
        })
        print(f"Resume result: {resume_result}")
    
    # 4. Check audit trail for both workflows
    print("\n=== Audit Trail for Normal Workflow ===")
    trail = await get_audit_trail(thread_id)
    print(f"Events: {len(trail['events'])}")
    for event in trail['events']:
        print(f"  {event['event']}: {event.get('ts', 'no_timestamp')}")
    
    print("\n=== Audit Trail for HITL Workflow ===")
    trail_2 = await get_audit_trail(thread_id_2)
    print(f"Events: {len(trail_2['events'])}")
    for event in trail_2['events']:
        print(f"  {event['event']}: {event.get('ts', 'no_timestamp')}")
    
    # 5. Check lock status
    print("\n=== Lock Status ===")
    lock_info = lock_manager.get_lock_info()
    print(f"Lock info: {lock_info}")


async def example_debug_workflow():
    """Example of debugging a problematic workflow"""
    
    thread_id = "problematic-workflow-456"
    audit = get_hitl_audit()
    
    # 1. Check if there are pending interrupts
    pending = await audit.get_pending_state(thread_id)
    if pending:
        print(f"Found pending interrupt: {pending}")
    
    # 2. Get complete audit trail
    trail = await get_audit_trail(thread_id)
    print(f"Complete audit trail: {trail}")
    
    # 3. Look for specific patterns in the logs
    events = trail.get("events", [])
    
    # Check for duplicate interrupts
    interrupt_events = [e for e in events if "INTERRUPT_RAISED" in e.get("event", "")]
    if len(interrupt_events) > 1:
        print(f"WARNING: Multiple interrupts detected: {len(interrupt_events)}")
        for i, event in enumerate(interrupt_events):
            print(f"  Interrupt {i+1}: {event}")
    
    # Check for re-entry after completion
    reentry_events = [e for e in events if "HITL_REENTRY_AFTER_COMPLETED" in e.get("event", "")]
    if reentry_events:
        print(f"SMOKING GUN: Node re-entry after completion detected!")
        for event in reentry_events:
            print(f"  Re-entry: {event}")
    
    # Check for concurrent execution attempts
    concurrent_events = [e for e in events if "CONCURRENT_CALL_BLOCKED" in e.get("event", "")]
    if concurrent_events:
        print(f"Concurrent execution attempts blocked: {len(concurrent_events)}")
        for event in concurrent_events:
            print(f"  Blocked: {event}")


async def example_production_integration():
    """Example of production integration patterns"""
    
    # 1. Use Redis store in production
    try:
        import redis.asyncio as redis
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        
        from core.observability.hitl_audit import HitlAudit
        production_audit = HitlAudit(store=RedisStore(redis_client))
        
        # Set as global instance
        from core.observability.hitl_audit import set_hitl_audit
        set_hitl_audit(production_audit)
        
        print("Production audit system initialized with Redis")
        
    except ImportError:
        print("Redis not available, using in-memory store")
    
    # 2. Use Redis locks in production
    try:
        import redis.asyncio as redis
        redis_client = redis.Redis(host='localhost', port=6379, db=0)
        
        from tests.controllers.locks import LockManager, set_lock_manager
        production_locks = LockManager(redis=redis_client)
        set_lock_manager(production_locks)
        
        print("Production lock system initialized with Redis")
        
    except ImportError:
        print("Redis not available, using local locks")
    
    # 3. Add assertions in staging
    thread_id = "staging-test-789"
    audit = get_hitl_audit()
    
    try:
        # This will fail loudly if there are pending interrupts after completion
        await audit.assert_no_pending_on_done(thread_id)
        print("✅ No pending interrupts - workflow completed cleanly")
    except AssertionError as e:
        print(f"❌ Workflow left pending interrupts: {e}")


class RedisStore:
    """Example Redis store implementation for production"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
    
    async def append(self, thread_id: str, record: Dict[str, Any]) -> None:
        """Append record to thread's event list"""
        key = f"hitl:events:{thread_id}"
        await self.redis.rpush(key, str(record))
        await self.redis.expire(key, 86400)  # 24 hour TTL
    
    async def set(self, thread_id: str, data: Dict[str, Any]) -> None:
        """Set thread data"""
        key = f"hitl:state:{thread_id}"
        await self.redis.set(key, str(data), ex=86400)
    
    async def get(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get thread data"""
        key = f"hitl:state:{thread_id}"
        data = await self.redis.get(key)
        return eval(data) if data else None
    
    async def all(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all events for thread"""
        key = f"hitl:events:{thread_id}"
        events = await self.redis.lrange(key, 0, -1)
        return [eval(event) for event in events]


class FileStore:
    """File-based store implementation for persistent audit storage"""
    
    def __init__(self, directory: str):
        self.directory = directory
        import os
        os.makedirs(directory, exist_ok=True)
    
    def _get_events_file(self, thread_id: str) -> str:
        """Get path to events file for a thread"""
        return os.path.join(self.directory, f"{thread_id}_events.jsonl")
    
    def _get_state_file(self, thread_id: str) -> str:
        """Get path to state file for a thread"""
        return os.path.join(self.directory, f"{thread_id}_state.json")
    
    async def append(self, thread_id: str, record: Dict[str, Any]) -> None:
        """Append record to thread's event list"""
        import json
        events_file = self._get_events_file(thread_id)
        
        # Append event to JSONL file
        with open(events_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(record) + '\n')
    
    async def set(self, thread_id: str, data: Dict[str, Any]) -> None:
        """Set thread data"""
        import json
        state_file = self._get_state_file(thread_id)
        
        # Write state to JSON file
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    async def get(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get thread data"""
        import json
        state_file = self._get_state_file(thread_id)
        
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return None
        return None
    
    async def all(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all events for thread"""
        import json
        events_file = self._get_events_file(thread_id)
        
        events = []
        if os.path.exists(events_file):
            try:
                with open(events_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            events.append(json.loads(line))
            except Exception:
                pass
        return events


if __name__ == "__main__":
    # Run examples
    asyncio.run(example_workflow_execution())
    asyncio.run(example_debug_workflow())
    asyncio.run(example_production_integration())
