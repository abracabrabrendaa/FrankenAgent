#!/usr/bin/env python3
"""
Multi-Bot Slack Socket Mode Runner
Runs multiple Slack bots with Socket Mode using existing adapter
"""

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

import asyncio
import multiprocessing
from core.tools.channels.slack.adapter import SlackAdapter
from core.tools.channels.config_utils import get_session_id

class MultiBotSocketRunner:
    """Run multiple Slack bots with Socket Mode"""
    
    def __init__(self, config_path: str = "core/tools/channels/slack/config.yaml"):
        self.adapter = SlackAdapter(config_path)
        self.processes = []
    
    def start_bot_process(self, bot_config: dict):
        """Start a single bot in its own process"""
        bot_id = bot_config['bot_id']
        token = bot_config['token']
        app_token = bot_config['app_token']
        
        print(f"🚀 Starting bot process: {bot_id}")
        

        
        # Create app and handler in the process
        app = App(token=token)
        
        @app.event("message")
        @app.event("app_mention")
        def handle_message(event, say):
            try:
                # Convert event to expected format
                session_id = get_session_id(
                    event.get("user"),
                    event.get("channel"),
                    event.get("thread_ts")
                )
                message_data = {
                    "user": event.get("user"),
                    "text": event.get("text", ""),
                    "channel": event.get("channel"),
                    "ts": event.get("ts"),
                    "thread_ts": event.get("thread_ts"),
                    "conversation_id": session_id
                }
                
                # Route to appropriate agent via adapter (sync wrapper)
                response = self.route_message_sync(bot_id, message_data)
                if response:
                    say(response)
            except Exception as e:
                print(f"❌ Error in bot {bot_id}: {e}")
                say("Sorry, I encountered an error processing your message.")
        
        handler = SocketModeHandler(app, app_token)
        handler.start()  # This blocks until stopped
    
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
    
    def start_all(self):
        """Start all bots in separate processes"""
        bots = self.adapter.get_all_bots()
        if not bots:
            print("❌ No bots configured or all bots missing tokens")
            return
        
        print(f"🔌 Starting {len(bots)} bots with Socket Mode...")
        
        # Start all bots in separate processes
        for bot_config in bots:
            if bot_config.get('token') and bot_config.get('app_token'):
                process = multiprocessing.Process(
                    target=self.start_bot_process,
                    args=(bot_config,)
                )
                process.start()
                self.processes.append(process)
                print(f"✅ Bot {bot_config['bot_id']} started in process")
        
        # Wait for all processes
        try:
            print("🎉 All bots started successfully!")
            print("Press Ctrl+C to stop all bots")
            
            for process in self.processes:
                process.join()
                
        except KeyboardInterrupt:
            print("\n🛑 Shutting down all bots...")
            for process in self.processes:
                process.terminate()
                process.join()
            print("✅ All bots stopped")

# Global runner instance
socket_runner = MultiBotSocketRunner()

if __name__ == "__main__":
    socket_runner.start_all()
