#!/usr/bin/env python3
"""
Test script to verify the notification tool logging bug is fixed
"""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_notification_tool():
    """Test that the notification tool can be imported and used without logging errors"""
    
    print("🧪 Testing notification tool logging fix...")
    
    try:
        # Test 1: Import the notification tool
        print("📦 Testing import...")
        from core.frameworks.langgraph.node_types.tool_nodes.wrappers.notification_tool import NotificationTool
        print("✅ Import successful")
        
        # Test 2: Create notification tool instance
        print("🔧 Testing instantiation...")
        tool = NotificationTool()
        print("✅ Instantiation successful")
        
        # Test 3: Test template resolution
        print("📝 Testing template resolution...")
        test_state = {
            "current_cluster_name": "test_cluster",
            "articles": [{"title": "Test Article", "summary": "Test Summary"}]
        }
        test_template = "📰 RSS Summary for {{current_cluster_name}}: {{articles}}"
        
        resolved = tool.resolve_template(test_template, test_state)
        print(f"✅ Template resolution successful: {resolved[:50]}...")
        
        # Test 4: Test channel registry import (this was causing the logging error)
        print("🔌 Testing channel registry import...")
        from core.tools.channels.registry import channel_registry
        print("✅ Channel registry import successful")
        
        print("\n🎉 All tests passed! The notification tool logging bug has been fixed.")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_notification_tool())
    sys.exit(0 if success else 1)
