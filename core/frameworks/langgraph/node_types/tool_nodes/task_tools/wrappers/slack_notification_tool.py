#!/usr/bin/env python3
"""
Slack Notification Tool - Simple Slack notifications using LangGraph's native system
"""

from typing import Dict, Any
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_slack_notification_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the slack notification tool callable"""
    
    # Capture per-tool config here
    channel = config.get("channel", "#general")
    message_template = config.get("message_template", "Notification sent")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Slack notification tool execution"""
        try:
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Format message using template
            message = message_template
            for key, value in inputs.items():
                placeholder = f"{{{{{key}}}}}"
                if placeholder in message:
                    message = message.replace(placeholder, str(value))
            
            # For now, just print the notification (you can integrate with real Slack API later)
            print(f"📱 SLACK NOTIFICATION to {channel}: {message}")
            
            return {
                "status": "success",
                "channel": channel,
                "message": message,
                "slack_response": f"Message sent to {channel}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "channel": channel,
                "slack_response": f"Failed to send message: {str(e)}"
            }
    
    return run


# Module-level registration (executes on import)
get_workflow_task_registry().register("slack_notification", build_slack_notification_tool)
