#!/usr/bin/env python3
"""
Quick test script to verify HITL fixes are working
"""

import os
import asyncio
from pathlib import Path

# Set environment for testing
os.environ['HITL_CLI'] = '1'  # Enable CI mode for testing

async def test_hitl_fixes():
    """Test that the HITL fixes are working correctly"""
    print("🧪 Testing HITL fixes...")
    
    try:
        # Import and run the smoke test
        from scripts.pure_python_hitl_v2_smoke import main
        await main()
        print("✅ HITL smoke test completed successfully")
        
    except Exception as e:
        print(f"❌ HITL test failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(test_hitl_fixes())
