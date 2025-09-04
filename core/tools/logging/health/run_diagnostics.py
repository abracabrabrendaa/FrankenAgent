#!/usr/bin/env python3
"""
Main diagnostic runner for DisplaySink issues

Run this in your real app to diagnose why DisplaySink isn't working.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

def run_diagnostics():
    """Run all diagnostic checks"""
    print("🔍 DisplaySink Diagnostic Kit")
    print("=" * 50)
    
    # Initialize logger first so it's available to all sections
    logger = None
    try:
        from core.tools.logging.core.manager import get_logger
        logger = get_logger()
    except Exception as e:
        print(f"   ❌ Failed to initialize logger: {e}")
        return
    
    # 1. Check environment variables
    print("\n1️⃣ Environment Check:")
    tap_enabled = os.getenv("LOG_DISPLAY_TAP", "false").lower() == "true"
    assert_enabled = os.getenv("DISPLAY_ASSERT", "false").lower() == "true"
    tap_path = os.getenv("DISPLAY_TAP_PATH", "/tmp/display_tap.jsonl")
    
    print(f"   LOG_DISPLAY_TAP: {tap_enabled}")
    print(f"   DISPLAY_ASSERT: {assert_enabled}")
    print(f"   DISPLAY_TAP_PATH: {tap_path}")
    
    if not tap_enabled:
        print("   ⚠️  Set LOG_DISPLAY_TAP=true to enable event mirroring")
    
    # 2. Check sink state
    print("\n2️⃣ Sink State Check:")
    try:
        from core.tools.logging.health.print_sink_state import print_sink_state
        
        sm = logger.sink_manager
        sink_states = print_sink_state(sm)
        
        for state in sink_states:
            status = "❌ DISABLED" if state.get("disabled") else "✅ ENABLED"
            print(f"   {state['name']} -> {state.get('inner', 'N/A')}: {status}")
            if state.get("failures"):
                print(f"      Failures: {state['failures']}")
                
    except Exception as e:
        print(f"   ❌ Failed to check sink state: {e}")
    
    # 3. Check process registration
    print("\n3️⃣ Process Registration Check:")
    try:
        from core.tools.logging.health.process_registration_check import check_process_registration
        boot_info = check_process_registration(logger)
        print(f"   ✅ Process {boot_info['pid']} has {len(boot_info['sinks'])} sinks")
    except Exception as e:
        print(f"   ❌ Failed to check process registration: {e}")
    
    # 4. Test event emission
    print("\n4️⃣ Event Emission Test:")
    try:
        from core.tools.logging.health.ui_event_reproduction import emit_ui_debug_marker
        emit_ui_debug_marker()
        print("   ✅ Test event emitted")
        
        if tap_enabled:
            print(f"   📝 Check {tap_path} for captured events")
        else:
            print("   ⚠️  Enable LOG_DISPLAY_TAP=true to see captured events")
            
    except Exception as e:
        print(f"   ❌ Failed to emit test event: {e}")
    
    # 5. Contract check
    print("\n5️⃣ Contract Check:")
    try:
        from core.tools.logging.health.contract_checker import test_contract
        test_contract()
        print("   ✅ Contract test completed")
    except Exception as e:
        print(f"   ❌ Contract test failed: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Next Steps:")
    if tap_enabled:
        print(f"   1. Check {tap_path} for captured events")
        print("   2. Look for 'pre-handle' and 'post-handle' entries")
        print("   3. If no events appear, check circuit breaker state above")
    else:
        print("   1. Set LOG_DISPLAY_TAP=true and restart app")
        print("   2. Trigger UI action that should show events")
        print("   3. Check tap file for captured events")
    
    print("   4. If events appear in tap but not UI, check frontend subscription")
    print("   5. If no events in tap, check circuit breaker or process registration")

if __name__ == "__main__":
    run_diagnostics()
