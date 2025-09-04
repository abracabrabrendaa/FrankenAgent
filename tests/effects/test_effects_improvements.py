#!/usr/bin/env python3
"""
Test effects system improvements.
"""

import asyncio
from core.frameworks.langgraph.core.graph.tee_node import tee_node


async def test_predicate_compilation():
    """Test predicate compilation and evaluation."""
    print("🧪 Testing predicate compilation...")
    
    # Test state
    state = {
        "article_count": 5,
        "error_count": 0,
        "status": "completed",
        "__current_node__": "test_node"
    }
    
    # Test rules with different predicate types
    rules = [
        {
            "predicate": lambda s: s.get("article_count", 0) > 0,
            "to": "notify_success",
            "payload_template": {"message": "Articles found: {{article_count}}"}
        },
        {
            "predicate": lambda s: s.get("error_count", 0) > 0,
            "to": "notify_error", 
            "payload_template": {"message": "Errors found: {{error_count}}"}
        },
        {
            "predicate": lambda s: s.get("status") == "completed",
            "to": "log_completion",
            "payload_template": {"status": "{{status}}"}
        }
    ]
    
    # Execute tee node
    result = await tee_node(state, {"rules": rules})
    
    print(f"✅ Tee node result: {result}")
    return result


async def test_batching_and_deduplication():
    """Test batching by tool and deduplication."""
    print("🧪 Testing batching and deduplication...")
    
    state = {"user_id": "123", "order_id": "456"}
    
    # Multiple effects to same tool (should batch)
    rules = [
        {
            "predicate": lambda s: True,
            "to": "send_slack_notification",
            "payload_template": {"message": "Order {{order_id}} processed"}
        },
        {
            "predicate": lambda s: True,
            "to": "send_slack_notification", 
            "payload_template": {"message": "Order {{order_id}} completed"}
        },
        {
            "predicate": lambda s: True,
            "to": "send_email",
            "payload_template": {"to": "user@example.com", "subject": "Order {{order_id}}"}
        }
    ]
    
    result = await tee_node(state, {"rules": rules})
    print(f"✅ Batching result: {result}")
    return result


async def test_template_rendering():
    """Test template rendering with missing variables."""
    print("🧪 Testing template rendering...")
    
    state = {"available_var": "hello"}
    
    rules = [
        {
            "predicate": lambda s: True,
            "to": "test_tool",
            "payload_template": {
                "message": "Available: {{available_var}}, Missing: {{missing_var}}"
            }
        }
    ]
    
    result = await tee_node(state, {"rules": rules})
    print(f"✅ Template rendering result: {result}")
    return result


async def main():
    """Run all tests."""
    print("🚀 Testing Effects System Improvements")
    print("=" * 50)
    
    await test_predicate_compilation()
    print()
    
    await test_batching_and_deduplication()
    print()
    
    await test_template_rendering()
    print()
    
    print("✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
