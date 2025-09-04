#!/usr/bin/env python3
"""
UserProxyAgent - User proxy agent for collaboration

This agent implements user proxy functionality using the corev2 BaseAgent
infrastructure and collaboration patterns.
"""

import asyncio
from typing import Dict, Any, Optional, Callable, Sequence
from core.agents.core.infra.agno_base import BaseAgent
from core.tools.logging.core.manager import get_logger
from core.frameworks.autogen import CancellationToken, TextMessage, Response

class UserProxyAgent(BaseAgent):
    """
    Simple UserProxyAgent that follows AutoGen's pattern.
    
    Key features:
    - Takes input function (sync or async)
    - Handles cancellation tokens
    - Returns user input as responses
    - Optional audit logging for HITL integration
    - No HITL parsing duplication
    """
    
    def __init__(
        self,
        name: str = "human",
        role: str = "Human User",
        goal: str = "Provide human input",
        input_func: Optional[Callable] = None,
        **kwargs
    ):
        # Initialize BaseAgent
        super().__init__(
            name=name,
            role=role,
            goal=goal,
            backstory="A human user who provides input when requested",
            **kwargs
        )
        
        # Store input function for potential future use
        self.input_func = input_func
        
        # Log initialization using corev2 telemetry pattern
        get_logger().emit("debug",message="user_proxy_initialized", category="agent", 
                 agent=self.name, role=self.role, goal=self.goal,
                 input_func_type=type(self.input_func).__name__ if self.input_func else "builtin_input")

    # ── CORE BRAIN (Simple - just get user input) ────────────────
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simple brain - just get user input and return it.
        
        Follows AutoGen's pattern: take prompt, get input, return response.
        """
        user_text = ctx.get("user_text", "Enter your response: ")
        
        # Get user input (follow AutoGen's _get_input pattern)
        user_input = await self._get_input(user_text, None)
        
        return {
            "reply": user_input,
            "metadata": {"source": "human"}
        }

    # ── AUTO-GEN STYLE INPUT HANDLING ────────────────────────────
    async def _get_input(self, prompt: str, cancellation_token: Optional[CancellationToken]) -> str:
        """
        Handle input based on function signature - exactly like AutoGen.
        
        This is the core method that makes UserProxyAgent work.
        """
        try:
            # Always use run_in_executor for non-blocking input
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, input, prompt)
            
            # Check for cancellation after input
            if cancellation_token and cancellation_token.is_cancelled:
                raise asyncio.CancelledError("Input cancelled")
            
            return result.strip()
                
        except asyncio.CancelledError:
            raise
        except Exception as e:
            raise RuntimeError(f"Failed to get user input: {str(e)}") from e

    # ── AUTO-GEN COMPATIBLE MESSAGE HANDLING ─────────────────────
    async def on_messages(self, messages: Sequence[TextMessage], cancellation_token: CancellationToken) -> Response:
        """
        Handle incoming messages by requesting user input - AutoGen pattern.
        
        This is the main interface that AutoGen expects.
        """
        try:
            # Get the last message content as prompt
            if messages:
                prompt = messages[-1].content
            else:
                prompt = "Enter your response: "
            
            # Log the request using unified logging system
            get_logger().emit("autogen_request", 
                agent_name=self.name,
                prompt=prompt,
                message_count=len(messages)
            )
            
            # Get user input
            user_input = await self._get_input(prompt, cancellation_token)
            
            # Log the response using unified logging system
            get_logger().emit("autogen_response", 
                agent_name=self.name,
                user_input=user_input,
                input_length=len(user_input)
            )
            
            # Return AutoGen Response format
            return Response(
                chat_message=TextMessage(
                    content=user_input,
                    source=self.name
                )
            )
            
        except asyncio.CancelledError:
            raise
        except Exception as e:
            # Log errors using unified logging system
            get_logger().emit("autogen_error", 
                agent_name=self.name,
                error=str(e),
                error_type=type(e).__name__
            )
            raise RuntimeError(f"Failed to get user input: {str(e)}") from e

    # ── UTILITY METHODS ───────────────────────────────────────────
    def set_input_function(self, input_func: Callable) -> None:
        """Set a new input function."""
        self.input_func = input_func
        # Log input function change using corev2 telemetry pattern
        get_logger().emit("debug",message="input_function_changed", category="agent",
                 agent=self.name, role=self.role, goal=self.goal,
                 new_function_type=type(input_func).__name__)
    

