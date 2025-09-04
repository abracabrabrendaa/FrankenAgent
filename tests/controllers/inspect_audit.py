#!/usr/bin/env python3
"""
Direct Audit Inspection - Check what's in the audit system
"""

from core.observability.hitl_audit import get_hitl_audit


def inspect_audit():
    """Directly inspect the audit system"""
    
    print("🔍 Direct Audit System Inspection")
    print("=" * 50)
    
    # Get the audit system
    audit = get_hitl_audit()
    
    print(f"Audit system type: {type(audit)}")
    print(f"Store type: {type(audit.store)}")
    
    # Check if store has data
    if hasattr(audit.store, '_data'):
        data = audit.store._data
        print(f"\n📊 In-memory store data:")
        print(f"   Keys: {list(data.keys())}")
        
        for thread_id, thread_data in data.items():
            print(f"\n🧵 Thread: {thread_id}")
            print(f"   Events: {len(thread_data.get('events', []))}")
            print(f"   Pending: {thread_data.get('pending') is not None}")
            
            # Show events
            events = thread_data.get('events', [])
            if events:
                print("   Event timeline:")
                for i, event in enumerate(events):
                    ts = event.get('ts', 'no_timestamp')
                    event_type = event.get('event', 'unknown')
                    print(f"     {i+1:2d}. {ts}: {event_type}")
                    
                    # Show key details
                    if "INTERRUPT" in event_type:
                        print(f"         Token: {event.get('token', 'N/A')}")
                    elif "RESUME" in event_type:
                        print(f"         Decision keys: {event.get('decision_keys', 'N/A')}")
                    elif "HITL_REENTRY" in event_type:
                        print(f"         🚨 RE-ENTRY DETECTED!")
                        print(f"         Node: {event.get('node', 'N/A')}")
            
            # Show pending state
            pending = thread_data.get('pending')
            if pending:
                print(f"   ⚠️  PENDING INTERRUPT:")
                print(f"      Token: {pending.get('token', 'N/A')}")
                print(f"      Created: {pending.get('created_at', 'N/A')}")
                print(f"      Interrupt keys: {list(pending.get('interrupt', {}).keys())}")
    
    else:
        print("❌ Store doesn't have _data attribute")
        print(f"   Store attributes: {dir(audit.store)}")
    
    print(f"\n✅ Inspection complete!")


if __name__ == "__main__":
    inspect_audit()
