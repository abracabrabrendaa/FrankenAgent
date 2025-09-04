#!/usr/bin/env python3
"""
Slack Channel Adapter - Slack-specific channel adapter
"""

import yaml
import os
from typing import Dict, Any, Optional
from pathlib import Path
from core.tools.channels.base_adapter import BaseChannelAdapter
from core.tools.channels.registry import channel_registry
from core.tools.channels.config_utils import load_channel_config, get_bot_mappings
from core.memory.enhanced_memory import EnhancedMemory
from core.tools.logging.core.manager import get_logger

class SlackAdapter(BaseChannelAdapter):
    """Slack-specific channel adapter"""
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            # Always use absolute path to config.yaml in this package
            base_dir = Path(__file__).parent
            config_path = str(base_dir / "config.yaml")
        self.config_path = config_path
        self.bot_mappings = self._load_config()
        get_logger().emit("debug", message=f"SlackAdapter initialized with {len(self.bot_mappings)} bot mappings", category="channels")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load bot mappings from config file"""
        config = load_channel_config(self.config_path)
        return get_bot_mappings(config)
    
    async def route_message(self, source_id: str, message_data: dict) -> str:
        """
        Route message to appropriate agent
        
        Args:
            source_id: Slack bot ID
            message_data: Message data from Slack
            
        Returns:
            Response text to send back to Slack
        """
        bot_config = self.bot_mappings.get(source_id)
        if not bot_config:
            get_logger().emit("debug", message=f"Unknown bot ID: {source_id}", category="channels")
            return "Sorry, I don't recognize this bot. Please check the configuration."
        
        agent_name = bot_config.get('agent')
        get_logger().emit("debug", message=f"Routing message from bot {source_id} to agent: {agent_name}", category="channels")
        
        try:
            # Use AgentService for direct agent creation
            from core.agents.core.services.agent_service import AgentService
            agent_service = AgentService()
            # Create agent without executor (returns agent instance directly)
            agent_result = agent_service.create_agent(agent_name, with_executor=False)
            # Ensure we have the agent instance, not a tuple
            agent = agent_result if not isinstance(agent_result, tuple) else agent_result[0]
            
            # 🔍 DEBUG: Log which module the agent came from
            get_logger().emit("debug", message=f"AGENT MODULE: {agent.__class__.__module__}", category="channels")
            
            # Extract message text from Slack data
            message_text = message_data.get('text', '')
            user_id = message_data.get('user', 'unknown')
            
            # 🧹 Clean message: Strip Slack mentions (<@U1234567890>)
            import re
            cleaned_message = re.sub(r'<@[A-Z0-9]+>', '', message_text).strip()
            
            # Prepare inputs for the agent - use universal format
            session_id = message_data.get('conversation_id')
            if not session_id:
                session_id = f"fallback_{user_id}"
                get_logger().emit("debug", message=f"session_id missing, using fallback: {session_id}", category="channels")
            # --- PATCH: Load state from EnhancedMemory ---
            memory = EnhancedMemory(agent_name)
            session_data = memory.get_or_create_session(session_id)
            loaded_state = session_data.get("state", {})
            inputs = {
                "user_msg": cleaned_message,
                "state": loaded_state,  # <-- pass loaded state
                "event": None,
                "session_id": session_id
            }
            
            # Call the agent's run method
            result = await agent.run(inputs)
            
            # 🔍 DEBUG: Log raw agent output to see what we're getting
            get_logger().emit("debug", message=f"RAW AGENT OUTPUT: {repr(result)}", category="channels")
            
            # --- PATCH: Save updated state back to EnhancedMemory ---
            if isinstance(result, dict) and "state" in result:
                memory.store_conversation_state(session_id, result["state"])
            
            # 🔧 DYNAMIC: Unwrap agent response (works for all agent types)
            response_message = self._extract_response_text(result)
            
            return response_message
            
        except Exception as e:
            print(f"❌ Error routing message to agent {agent_name}: {e}")
            return f"Sorry, I encountered an error processing your message: {str(e)}"
    
    async def send_message(self, target_id: str, message: str) -> bool:
        """
        Send message to Slack channel
        
        Args:
            target_id: Slack channel ID
            message: Message text to send
            
        Returns:
            True if message sent successfully, False otherwise
        """
        try:
            # Determine which token to use based on channel
            token = self._get_token_for_channel(target_id)
            if not token:
                print(f"❌ No token found for channel: {target_id}")
                return False
            
            # Send message using Slack API
            import aiohttp
            
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            payload = {"channel": target_id, "text": message}
            
            print(f"📤 Sending Slack message to {target_id} using token: {token[:10]}...")
            
            async with aiohttp.ClientSession() as session:
                async with session.post("https://slack.com/api/chat.postMessage", 
                                      headers=headers, json=payload) as response:
                    result_data = await response.json()
                    
                    if result_data.get("ok"):
                        print(f"✅ Slack message sent successfully to {target_id}")
                        return True
                    else:
                        print(f"❌ Slack message failed: {result_data.get('error')}")
                        return False
            
        except Exception as e:
            print(f"❌ Error sending Slack message: {e}")
            return False
    
    def _get_token_for_channel(self, channel: str) -> Optional[str]:
        """
        Get the appropriate app token for a given channel
        
        Args:
            channel: Slack channel name or ID
            
        Returns:
            App token string or None if not found
        """
        # Map channels to app tokens
        if channel in ["#blog-maker", "blog-maker"]:
            # Blog maker channel uses slack_blog_token (app token)
            return os.getenv("slack_blog_token")
        elif channel in ["#daily-news", "daily-news"]:
            # Daily news channel uses SLACK_TOKEN (app token)
            return os.getenv("SLACK_TOKEN")
        else:
            # Default to slack_blog_token for other channels
            return os.getenv("slack_blog_token")
    
    def get_socket_token_for_bot(self, bot_id: str) -> Optional[str]:
        """
        Get the socket token for a specific bot
        
        Args:
            bot_id: Bot ID to get socket token for
            
        Returns:
            Socket token string or None if not found
        """
        bot_config = self.bot_mappings.get(bot_id)
        if not bot_config:
            return None
        
        socket_token_env = bot_config.get('socket_token_env')
        if socket_token_env:
            return os.getenv(socket_token_env)
        
        return None
    
    def get_app_token_for_bot(self, bot_id: str) -> Optional[str]:
        """
        Get the app token for a specific bot
        
        Args:
            bot_id: Bot ID to get app token for
            
        Returns:
            App token string or None if not found
        """
        bot_config = self.bot_mappings.get(bot_id)
        if not bot_config:
            return None
        
        app_token_env = bot_config.get('app_token_env')
        if app_token_env:
            return os.getenv(app_token_env)
        
        return None
    
    def is_socket_mode_enabled(self, bot_id: str) -> bool:
        """
        Check if socket mode is enabled for a bot
        
        Args:
            bot_id: Bot ID to check
            
        Returns:
            True if socket mode is enabled, False otherwise
        """
        bot_config = self.bot_mappings.get(bot_id)
        if not bot_config:
            return False
        
        return bot_config.get('socket_mode', False)
    
    def get_bot_config(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """Get bot configuration by ID"""
        return self.bot_mappings.get(bot_id)
    
    def list_bots(self) -> list:
        """List all configured bot IDs"""
        return list(self.bot_mappings.keys())
    
    def get_all_bots(self) -> list:
        """Get all bot configurations with tokens"""
        bots = []
        for bot_id, config in self.bot_mappings.items():
            bot_config = {
                'bot_id': bot_id,
                'token': self.get_app_token_for_bot(bot_id),
                'app_token': self.get_socket_token_for_bot(bot_id),
                **config  # Include all other config
            }
            bots.append(bot_config)
        return bots
    
    def _extract_response_text(self, result: Any) -> str:
        """
        Dynamically extract response text from agent result.
        Works with multiple agent response formats:
        - Dict with 'reply' key (BusinessBlogWriter style)
        - Dict with 'message' key (legacy style)
        - Dict with 'response' key (alternative style)
        - Plain string (simple agents)
        - Any other format converted to string
        """
        if isinstance(result, dict):
            # Try common response keys in order of preference
            for key in ['reply', 'message', 'response', 'output', 'text']:
                if key in result and result[key]:
                    return str(result[key])
            
            # If no common keys found, try to find any string value (but skip internal fields)
            skip_keys = {'stage', 'state', 'event', 'user_id', 'context', 'iteration_count'}
            for key, value in result.items():
                if key not in skip_keys and isinstance(value, str) and value.strip():
                    return value
            
            # Fallback: convert dict to string
            return str(result)
        else:
            # Handle non-dict results (strings, etc.)
            return str(result) if result else "No response generated"

# Register with global registry
channel_registry.register_adapter("slack", SlackAdapter()) 