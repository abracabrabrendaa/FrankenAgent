#!/usr/bin/env python3
"""
Single Router Slack Bolt Server
Routes messages to bots using existing adapter
"""

import os
import asyncio
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from core.tools.channels.slack.adapter import SlackAdapter
from core.tools.channels.config_utils import get_session_id

class SlackBoltServer:
    """Bolt server for routing messages to bots"""
    
    def __init__(self, config_path: str = "core/tools/channels/slack/config.yaml"):
        self.adapter = SlackAdapter(config_path)
        # Use a router token (can be any valid bot token)
        router_token = os.getenv("slack_blog_token")  # Use existing token
        self.app = App(token=router_token)
        self.setup_handlers()
        
        # Memory store for testing – replace with Redis later
        self.user_memory = {}
    
    def setup_handlers(self):
        """Setup Bolt handlers for message routing"""
        
        @self.app.event("app_mention")
        @self.app.event("message")
        def handle_message_events(body, say, logger):
            event = body.get("event", {})
            bot_user_id = body.get("authorizations", [{}])[0].get("user_id")
            
            if not bot_user_id:
                logger.warn("No bot ID found in event, skipping.")
                return
            
            # Get bot config from your existing adapter
            bot_config = self.adapter.get_bot_config(bot_user_id)
            if not bot_config:
                logger.warn(f"No bot registered for ID: {bot_user_id}")
                say("Sorry, I'm not configured to respond yet.")
                return
            
            user_id = event.get("user")
            text = event.get("text")
            
            # Add session_id using get_session_id
            session_id = get_session_id(
                event.get("user"),
                event.get("channel"),
                event.get("thread_ts")
            )
            message_data = {
                "user": event.get("user"),
                "text": event.get("text"),
                "channel": event.get("channel"),
                "ts": event.get("ts"),
                "thread_ts": event.get("thread_ts"),
                "conversation_id": session_id
            }
            
            # Get memory for user
            memory = self.user_memory.get(user_id, {})
            
            # Route to your existing adapter logic
            response = self.handle_message_with_adapter(bot_user_id, user_id, text, memory)
            
            # Update memory
            self.user_memory[user_id] = response.get("memory", memory)
            
            # Send response
            say(response.get("output", "No response."))
    
    def handle_message_with_adapter(self, bot_id: str, user_id: str, text: str, memory: dict):
        """Handle message using your existing adapter logic"""
        try:
            # Prepare message data (similar to your existing events handler)
            message_data = {
                "user": user_id,
                "text": text,
                "channel": "unknown",  # Bolt doesn't provide this directly
                "ts": "unknown",
                "thread_ts": None
            }
            
            # Use your existing adapter to route to agent (sync wrapper)
            response = self.route_message_sync(bot_id, message_data)
            
            return {
                "output": response,
                "memory": memory  # Keep existing memory for now
            }
            
        except Exception as e:
            print(f"❌ Error handling message: {e}")
            return {
                "output": "Sorry, I encountered an error processing your message.",
                "memory": memory
            }
    
    def route_message_sync(self, bot_id: str, message_data: dict) -> str:
        """Synchronous wrapper for async route_message"""
        try:
            # Create event loop for async call
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Call async method
            response = loop.run_until_complete(
                self.adapter.route_message(bot_id, message_data)
            )
            
            loop.close()
            return response
            
        except Exception as e:
            print(f"❌ Error routing message for bot {bot_id}: {e}")
            return "Sorry, I encountered an error processing your message."
    
    def start(self, socket_token: str):
        """Start Bolt server with Socket Mode"""
        handler = SocketModeHandler(self.app, socket_token)
        handler.start()

# Global server instance
slack_server = SlackBoltServer()
