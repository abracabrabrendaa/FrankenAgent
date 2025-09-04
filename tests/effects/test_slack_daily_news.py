
#!/usr/bin/env python3
"""
Test Script: Send Direct Message to Slack Daily-News Channel
Tests the Slack integration using the channel infrastructure
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

async def test_slack_daily_news():
    """Test sending a message to the #daily-news Slack channel"""
    
    print("🧪 Testing Slack Daily-News Channel Integration")
    print("=" * 50)
    
    # Check environment variables
    print("\n📋 Environment Variables Check:")
    slack_token = os.getenv("SLACK_TOKEN")
    slack_blog_token = os.getenv("slack_blog_token")
    slack_signing_secret = os.getenv("SLACK_SIGNING_SECRET")
    
    print(f"  SLACK_TOKEN: {'✅ Set' if slack_token else '❌ Not Set'}")
    print(f"  slack_blog_token: {'✅ Set' if slack_blog_token else '❌ Not Set'}")
    print(f"  SLACK_SIGNING_SECRET: {'✅ Set' if slack_signing_secret else '❌ Not Set'}")
    
    if not slack_token:
        print("\n⚠️  SLACK_TOKEN not set! This is required for #daily-news channel.")
        print("   Please set: export SLACK_TOKEN='your_slack_bot_token'")
        return False
    
    try:
        # Test 1: Channel Registry
        print("\n🔧 Test 1: Channel Registry")
        from core.tools.channels.registry import channel_registry
        print(f"  Available channels: {channel_registry.list_channels()}")
        
        # Test 2: Get Slack Adapter
        print("\n🔧 Test 2: Slack Adapter")
        slack_adapter = channel_registry.get_adapter("slack")
        print(f"  Slack adapter loaded: {type(slack_adapter).__name__}")
        
        # Test 3: Send Test Message
        print("\n🔧 Test 3: Send Test Message to #daily-news")
        test_message = "🧪 Test message from Slack integration test script\n\nThis is a test of the daily-news channel integration."
        
        print(f"  Sending message: {test_message[:50]}...")
        success = await slack_adapter.send_message("#daily-news", test_message)
        
        if success:
            print("  ✅ Message sent successfully!")
        else:
            print("  ❌ Failed to send message")
            return False
            
        # Test 4: Test with Notification Tool
        print("\n🔧 Test 4: Notification Tool Integration")
        from core.frameworks.langgraph.node_types.tool_nodes.wrappers.notification_tool import NotificationTool
        
        notification_tool = NotificationTool()
        result = await notification_tool.send_message({
            "recipient": "#daily-news",
            "message": "🔔 Test notification via NotificationTool\n\nTesting the notification tool integration with daily-news channel.",
            "channel_type": "slack"
        })
        
        print(f"  Notification result: {result}")
        
        if result.get("status") == "success":
            print("  ✅ Notification tool test successful!")
        else:
            print(f"  ❌ Notification tool test failed: {result}")
            return False
        
        print("\n🎉 All tests passed! Slack integration is working correctly.")
        return True
        
    except ImportError as e:
        print(f"\n❌ Import error: {e}")
        print("   Make sure you're running from the project root and virtual environment is activated")
        return False
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_slack_connection():
    """Test basic Slack API connection"""
    print("\n🔧 Test 5: Basic Slack API Connection")
    
    try:
        import aiohttp
        
        slack_token = os.getenv("SLACK_TOKEN")
        if not slack_token:
            print("  ❌ SLACK_TOKEN not set")
            return False
        
        headers = {"Authorization": f"Bearer {slack_token}"}
        
        async with aiohttp.ClientSession() as session:
            # Test auth.test endpoint
            async with session.post("https://slack.com/api/auth.test", headers=headers) as response:
                result = await response.json()
                
                if result.get("ok"):
                    print(f"  ✅ Slack API connection successful!")
                    print(f"     Team: {result.get('team')}")
                    print(f"     User: {result.get('user')}")
                    print(f"     Bot ID: {result.get('bot_id')}")
                    return True
                else:
                    print(f"  ❌ Slack API connection failed: {result.get('error')}")
                    return False
                    
    except Exception as e:
        print(f"  ❌ Connection test failed: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Starting Slack Daily-News Channel Integration Tests")
    print("=" * 60)
    
    # Run tests
    success = asyncio.run(test_slack_daily_news())
    
    if success:
        # Run additional connection test
        asyncio.run(test_slack_connection())
    
    print("\n" + "=" * 60)
    if success:
        print("🎯 Test Summary: All core tests passed!")
        print("   Your Slack integration is working correctly.")
    else:
        print("💥 Test Summary: Some tests failed!")
        print("   Check the error messages above and ensure:")
        print("   1. Virtual environment is activated")
        print("   2. SLACK_TOKEN environment variable is set")
        print("   3. You're running from the project root directory")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())
