#!/usr/bin/env python3
"""
Slack Events Handler - FastAPI endpoint for Slack Events API
Handles incoming Slack events and routes them through the channel adapter
"""

import asyncio
import hashlib
import hmac
import json
import os
import time
from typing import Dict, Any, Optional
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Import channel infrastructure
from core.tools.channels.slack.adapter import SlackAdapter
from core.tools.channels.registry import channel_registry
from core.tools.channels.config_utils import get_session_id

# Import logging utilities
try:
    from core.tools.external.fastlog import fastapi_logger, log_request, log_error
except ImportError:
    # Fallback logging if fastlog not available
    class FallbackLogger:
        def log_error(self, context, message, error):
            print(f"❌ [{context}] {message}: {error}")
        
        def log_request(self, method, path, client_ip, status_code, duration_ms, key):
            print(f"📝 [{method}] {path} - {status_code} ({duration_ms:.1f}ms)")
        
        def log_structured(self, data):
            print(f"📊 {data}")
    
    fastapi_logger = FallbackLogger()

# Pydantic Models for Slack Events
class SlackEvent(BaseModel):
    """Base Slack event model"""
    type: str = Field(..., description="Event type")
    event_id: str = Field(..., description="Unique event ID")
    event_time: int = Field(..., description="Event timestamp")
    team_id: str = Field(..., description="Team ID")

class SlackMessageEvent(SlackEvent):
    """Slack message event model"""
    type: str = Field(default="message", description="Event type")
    user: str = Field(..., description="User ID")
    text: str = Field(..., description="Message text")
    channel: str = Field(..., description="Channel ID")
    thread_ts: Optional[str] = Field(None, description="Thread timestamp")
    ts: str = Field(..., description="Message timestamp")

class SlackUrlVerification(BaseModel):
    """Slack URL verification challenge"""
    challenge: str = Field(..., description="Challenge string")
    token: str = Field(..., description="Verification token")

class SlackEventsRequest(BaseModel):
    """Slack Events API request model"""
    token: Optional[str] = Field(None, description="Verification token")
    challenge: Optional[str] = Field(None, description="URL verification challenge")
    type: str = Field(..., description="Request type")
    event: Optional[Dict[str, Any]] = Field(None, description="Event data")
    event_id: Optional[str] = Field(None, description="Event ID")
    event_time: Optional[int] = Field(None, description="Event timestamp")
    team_id: Optional[str] = Field(None, description="Team ID")

class SlackEventsHandler:
    """Handles Slack Events API requests using channel adapter"""
    
    def __init__(self, config_path: str = "core/tools/channels/slack/config.yaml"):
        self.slack_signing_secret = os.getenv("SLACK_SIGNING_SECRET")
        self.slack_bot_token = os.getenv("slack_blog_token")
        
        # Initialize Slack adapter
        self.slack_adapter = SlackAdapter(config_path)
        
        # Note: Adapter is already registered in adapter.py, no need to register again
        
        # Event type handlers
        self.event_handlers = {
            "message": self._handle_message_event,
            "app_mention": self._handle_app_mention_event,
        }
    
    def verify_slack_signature(self, request: Request, body: bytes) -> bool:
        """Verify Slack request signature for security"""
        if not self.slack_signing_secret:
            fastapi_logger.log_error("SIGNATURE_VERIFY", "No signing secret", 
                                   Exception("SLACK_SIGNING_SECRET not set"))
            return False
        
        # Get headers
        timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
        signature = request.headers.get("X-Slack-Signature", "")
        
        # Check timestamp (reject if older than 5 minutes)
        if abs(time.time() - int(timestamp)) > 300:
            fastapi_logger.log_error("SIGNATURE_VERIFY", "Timestamp too old", 
                                   Exception(f"Timestamp: {timestamp}"))
            return False
        
        # Create signature
        sig_basestring = f"v0:{timestamp}:{body.decode('utf-8')}"
        expected_signature = f"v0={hmac.new(self.slack_signing_secret.encode(), sig_basestring.encode(), hashlib.sha256).hexdigest()}"
        
        # Compare signatures
        if not hmac.compare_digest(expected_signature, signature):
            fastapi_logger.log_error("SIGNATURE_VERIFY", "Invalid signature", 
                                   Exception(f"Expected: {expected_signature[:20]}..., Got: {signature[:20]}..."))
            return False
        
        return True
    
    async def handle_slack_event(self, request: Request) -> JSONResponse:
        """Main handler for Slack Events API requests"""
        start_time = time.time()
        
        try:
            # Read request body
            body = await request.body()
            
            # Verify signature (skip for development if no secret)
            if self.slack_signing_secret and not self.verify_slack_signature(request, body):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
            
            # Parse request
            try:
                slack_request = SlackEventsRequest(**json.loads(body))
            except Exception as e:
                fastapi_logger.log_error("PARSE_REQUEST", "Failed to parse Slack request", e)
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request format")
            
            # Log request
            fastapi_logger.log_request(
                method=request.method,
                path=request.url.path,
                client_ip=request.client.host if request.client else "unknown",
                status_code=200,
                duration_ms=(time.time() - start_time) * 1000,
                key=f"slack_event_{slack_request.type}"
            )
            
            # Handle different request types
            if slack_request.type == "url_verification":
                return await self._handle_url_verification(slack_request)
            elif slack_request.type == "event_callback":
                return await self._handle_event_callback(slack_request)
            else:
                fastapi_logger.log_error("UNKNOWN_EVENT", f"Unknown event type: {slack_request.type}", 
                                       Exception("Unsupported event type"))
                return JSONResponse(content={"status": "ignored", "reason": "unsupported_event_type"})
                
        except HTTPException:
            raise
        except Exception as e:
            fastapi_logger.log_error("SLACK_EVENT_HANDLER", "Unexpected error", e)
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
    
    async def _handle_url_verification(self, request: SlackEventsRequest) -> JSONResponse:
        """Handle Slack URL verification challenge"""
        if not request.challenge:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing challenge")
        
        fastapi_logger.log_structured({
            "event_type": "slack_url_verification",
            "challenge": request.challenge[:20] + "..." if len(request.challenge) > 20 else request.challenge
        })
        
        return JSONResponse(content={"challenge": request.challenge})
    
    async def _handle_event_callback(self, request: SlackEventsRequest) -> JSONResponse:
        """Handle Slack event callbacks"""
        if not request.event:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing event data")
        
        event_type = request.event.get("type")
        if not event_type:
            return JSONResponse(content={"status": "ignored", "reason": "missing_event_type"})
        
        handler = self.event_handlers.get(event_type)
        
        if handler:
            try:
                result = await handler(request.event)
                return JSONResponse(content={"status": "processed", "event_type": event_type, "result": result})
            except Exception as e:
                fastapi_logger.log_error("EVENT_HANDLER", f"Error handling {event_type}", e)
                return JSONResponse(content={"status": "error", "event_type": event_type, "error": str(e)})
        else:
            fastapi_logger.log_structured({
                "event_type": "slack_event_ignored",
                "event_type_received": event_type,
                "supported_types": list(self.event_handlers.keys())
            })
            return JSONResponse(content={"status": "ignored", "event_type": event_type})
    
    async def _handle_message_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle message events (direct messages to bot)"""
        # Extract message data
        user_id = event_data.get("user")
        channel_id = event_data.get("channel")
        message_text = event_data.get("text", "")
        thread_ts = event_data.get("thread_ts")
        message_ts = event_data.get("ts")
        
        # Validate required fields
        if not user_id or not channel_id:
            return {"status": "skipped", "reason": "missing_user_or_channel"}
        
        # Skip bot messages and messages without text
        if event_data.get("bot_id") or not message_text.strip():
            return {"status": "skipped", "reason": "bot_message_or_empty"}
        
        # Create conversation ID
        conversation_id = get_session_id(user_id, channel_id, thread_ts)
        
        # Prepare message data for routing
        message_data = {
            "user_id": user_id,
            "channel_id": channel_id,
            "text": message_text,
            "thread_ts": thread_ts,
            "message_ts": message_ts,
            "conversation_id": conversation_id,
            "event_type": "message"
        }
        
        # Route message through channel adapter
        try:
            response = await self.slack_adapter.route_message(user_id, message_data)
            
            # Send response back to Slack
            if response:
                await self.slack_adapter.send_message(channel_id, response)
            
            return {
                "status": "processed",
                "conversation_id": conversation_id,
                "response_sent": bool(response)
            }
            
        except Exception as e:
            fastapi_logger.log_error("MESSAGE_ROUTING", f"Error routing message for {conversation_id}", e)
            return {"status": "error", "error": str(e)}
    
    async def _handle_app_mention_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle app mention events"""
        # Extract message data
        user_id = event_data.get("user")
        channel_id = event_data.get("channel")
        message_text = event_data.get("text", "")
        thread_ts = event_data.get("thread_ts")
        message_ts = event_data.get("ts")
        
        # Validate required fields
        if not user_id or not channel_id:
            return {"status": "skipped", "reason": "missing_user_or_channel"}
        
        # Skip bot messages and messages without text
        if event_data.get("bot_id") or not message_text.strip():
            return {"status": "skipped", "reason": "bot_message_or_empty"}
        
        # Create conversation ID
        conversation_id = get_session_id(user_id, channel_id, thread_ts)
        
        # Prepare message data for routing
        message_data = {
            "user_id": user_id,
            "channel_id": channel_id,
            "text": message_text,
            "thread_ts": thread_ts,
            "message_ts": message_ts,
            "conversation_id": conversation_id,
            "event_type": "app_mention"
        }
        
        # Route message through channel adapter
        try:
            response = await self.slack_adapter.route_message(user_id, message_data)
            
            # Send response back to Slack
            if response:
                await self.slack_adapter.send_message(channel_id, response)
            
            return {
                "status": "processed",
                "conversation_id": conversation_id,
                "response_sent": bool(response)
            }
            
        except Exception as e:
            fastapi_logger.log_error("MENTION_ROUTING", f"Error routing mention for {conversation_id}", e)
            return {"status": "error", "error": str(e)}

def register_slack_events_endpoint(app: FastAPI, config_path: str = "channels/slack/config.yaml"):
    """Register Slack events endpoint with FastAPI app"""
    handler = SlackEventsHandler(config_path)
    
    @app.post("/slack/events")
    async def slack_events_endpoint(request: Request):
        return await handler.handle_slack_event(request)
    
    @app.get("/slack/health")
    async def slack_health_check():
        return {"status": "healthy", "service": "slack_events", "timestamp": datetime.now().isoformat()}
    
    return handler 