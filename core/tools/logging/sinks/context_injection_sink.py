"""
Context Injection Sink for Prompt Context Debugging

Provides dedicated, environment-gated formatting for prompt context components.
Activated via CONTEXT_INJECTION_DEBUG=true environment variable.
"""

import os
from typing import Dict, Any
from core.tools.logging.core.base import BaseSink

class ContextInjectionSink(BaseSink):
    """Dedicated sink for prompt context injection with enhanced formatting"""
    
    def __init__(self):
        self._enabled = None  # Will be evaluated on each call
        
    @property
    def enabled(self) -> bool:
        """Check if context injection debugging is enabled via environment variable"""
        if self._enabled is None:
            self._enabled = os.getenv("CONTEXT_INJECTION_DEBUG", "false").lower() == "true"
        return self._enabled
    
    def handle(self, event: Dict[str, Any]):
        """Handle events, focusing on prompt_context category"""
        if not self.enabled:
            return
            
        event_type = event.get("type")
        category = event.get("category")
        
        # Only handle prompt_context events
        if event_type == "debug" and category == "prompt_context":
            self._format_prompt_context(event)
    
    def _format_prompt_context(self, event: Dict[str, Any]):
        """Format prompt context with clear component separation and colorization"""
        agent_name = event.get("agent_name", "unknown")
        prompt = event.get("prompt", "")
        event.get("mode", "unknown")
        
        # Print header
        print("\n" + "="*80)
        print(f"🔍 CONTEXT INJECTION DEBUG - {agent_name.upper()}")
        print("="*80)
        
        session_id = event.get("session_id")
        turn_number = event.get("turn_number")
        if session_id or turn_number is not None:
            session_info = []
            if session_id:
                session_info.append(f"session: {session_id}")
            if turn_number is not None:
                session_info.append(f"turn: {turn_number}")
            print(f"   {' | '.join(session_info)}")
        
        # Core Prompt Template Section
        template_length = event.get("template_length")
        if template_length is not None:
            print("\n📝 CORE PROMPT TEMPLATE:")
            print(f"   Length: {template_length} characters")
        
        # Final Prompt Content Section
        print("\n📝 FINAL PROMPT CONTENT:")
        print(f"   Length: {len(prompt) if isinstance(prompt, str) else 'N/A'} characters")
        print("   Content:")
        print("-" * 40)
        
        # Format prompt content with proper indentation
        if isinstance(prompt, str):
            # Split into lines and indent each line
            lines = prompt.split('\n')
            for line in lines:
                if line.strip():  # Only print non-empty lines
                    print(f"   {line}")
                else:
                    print()  # Preserve empty lines
        else:
            print(f"   {prompt}")
        
        print("-" * 40)
        
        # History Section (if available)
        history = event.get("history")
        if history:
            print("\n📚 CONVERSATION HISTORY:")
            if isinstance(history, list):
                for i, entry in enumerate(history[-6:], 1):  # Show last 6 entries
                    print(f"   {i}. {entry}")
            else:
                print(f"   {history}")
        
        # Additional Context Section
        additional_fields = {k: v for k, v in event.items() 
                           if k not in ["type", "category", "agent_name", "prompt", "mode", "session_id", "turn_number", "history"]}
        
        if additional_fields:
            print("\n🔧 ADDITIONAL CONTEXT:")
            for key, value in additional_fields.items():
                if isinstance(value, str) and len(value) > 100:
                    # Truncate long string values
                    print(f"   {key}: {value[:100]}...")
                else:
                    print(f"   {key}: {value}")
        
        # Footer
        print("\n" + "="*80 + "\n")
