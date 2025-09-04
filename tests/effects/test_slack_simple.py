#!/usr/bin/env python3
"""
Simple Slack Test Script
Tests sending messages to the #daily-news Slack channel using dotenv
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

async def test_slack_message():
    """Test sending a message to Slack #daily-news channel"""
    
    print("🧪 Testing Slack Integration")
    print("=" * 40)
    
    # Get Slack token from environment
    slack_token = os.getenv("SLACK_TOKEN")
    print(f"✅ Using SLACK_TOKEN: {slack_token[:10]}...")
    
    try:
        # Test basic Slack API connection first
        print("\n🔧 Testing Slack API connection...")
        import aiohttp
        
        headers = {"Authorization": f"Bearer {slack_token}"}
        
        async with aiohttp.ClientSession() as session:
            # Test auth.test endpoint
            async with session.post("https://slack.com/api/auth.test", headers=headers) as response:
                result = await response.json()
                
                if result.get("ok"):
                    print(f"✅ Slack API connection successful!")
                    print(f"   Team: {result.get('team')}")
                    print(f"   Bot: {result.get('user')}")
                else:
                    print(f"❌ Slack API connection failed: {result.get('error')}")
                    return False
        
        # Test sending message to #daily-news
        print("\n🔧 Sending test message to #daily-news...")
        
        test_message = "🧪 Test message from simple Slack test script\n\nThis is a test of the daily-news channel integration."
        
        payload = {
            "channel": "#daily-news",
            "text": test_message
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://slack.com/api/chat.postMessage",
                headers=headers,
                json=payload
            ) as response:
                result = await response.json()
                
                if result.get("ok"):
                    print("✅ Message sent successfully to #daily-news!")
                    print(f"   Message timestamp: {result.get('ts')}")
                    return True
                else:
                    print(f"❌ Failed to send message: {result.get('error')}")
                    return False
                    
    except ImportError:
        print("❌ aiohttp not installed. Install with: pip install aiohttp")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Main function"""
    print("🚀 Simple Slack Test Script")
    print("=" * 40)
    
    # Run the test
    success = asyncio.run(test_slack_message())
    
    print("\n" + "=" * 40)
    if success:
        print("🎉 Test successful! Your Slack integration is working.")
    else:
        print("💥 Test failed. Check the error messages above.")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())
