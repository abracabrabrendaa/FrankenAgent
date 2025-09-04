"""
Unified Message Converter for AutoGen compatibility.

This module consolidates all message conversion logic to eliminate duplication
across the autogen system.
"""

from typing import Dict, Any, Union, Optional, List, Literal
from core.frameworks.autogen.comms.messages import TextMessage, BaseChatMessage
from core.frameworks.autogen.base.types import CMMessage, CMMetadata, CMResult
from core.frameworks.autogen.collaboration.constants import (
    DEFAULT_SOURCE, 
    DEFAULT_UNKNOWN_SOURCE, 
    STATUS_COMPLETED,
    IS_STREAM_CHUNK_KEY,
    DELTA_KEY,
    SENDER_KEY
)


class MessageConverter:
    """Unified message conversion utility for AutoGen compatibility."""
    
    @staticmethod
    def to_text_message(
        content: str,
        source: str = DEFAULT_SOURCE,
        metadata: Optional[Dict[str, Any]] = None,
        is_stream_chunk: bool = False
    ) -> TextMessage:
        """Create a TextMessage with consistent defaults and metadata."""
        base_metadata = metadata or {}
        if is_stream_chunk:
            base_metadata[IS_STREAM_CHUNK_KEY] = True
            
        return TextMessage(
            content=content,
            source=source,
            metadata=base_metadata
        )
    
    @staticmethod
    def delta_to_text_message(delta: Dict[str, Any]) -> TextMessage:
        """Convert streaming delta to TextMessage (consolidates _to_text_message logic)."""
        return MessageConverter.to_text_message(
            content=delta.get(DELTA_KEY, ""),
            source=delta.get(SENDER_KEY, DEFAULT_SOURCE),
            metadata={
                IS_STREAM_CHUNK_KEY: True,
                **{k: v for k, v in delta.items() if k not in (DELTA_KEY, SENDER_KEY)}
            }
        )
    
    @staticmethod
    def message_to_text_message(
        msg: Union[BaseChatMessage, Dict[str, Any], Any],
        default_source: str = DEFAULT_UNKNOWN_SOURCE
    ) -> TextMessage:
        """Convert any message format to TextMessage (consolidates result_to_messages logic)."""
        if hasattr(msg, 'content') and hasattr(msg, 'source'):
            # BaseChatMessage object - use getattr for type safety
            content = getattr(msg, 'content', '')
            source = getattr(msg, 'source', default_source) or default_source
            return TextMessage(
                content=content,
                source=source
            )
        elif isinstance(msg, dict) and 'content' in msg and 'source' in msg:
            # Dictionary format
            return TextMessage(
                content=msg['content'],
                source=msg['source']
            )
        else:
            # Fallback for unknown format
            content = str(msg.get('content', msg)) if isinstance(msg, dict) else str(msg)
            source = msg.get('source', default_source) if isinstance(msg, dict) else default_source
            return TextMessage(content=content, source=source)
    
    @staticmethod
    def to_cm_message(
        msg: Union[BaseChatMessage, Dict[str, Any], Any],
        default_source: str = DEFAULT_SOURCE
    ) -> CMMessage:
        """Convert any message format to CMMessage (consolidates utils.collect logic)."""
        if hasattr(msg, 'content') and hasattr(msg, 'source'):
            # BaseChatMessage object - use getattr for type safety
            content = getattr(msg, 'content', '')
            source = getattr(msg, 'source', default_source) or default_source
            return CMMessage(
                content=content,
                source=source
            )
        else:
            # Fallback
            content = msg.get('content', str(msg)) if isinstance(msg, dict) else str(msg)
            source = msg.get('source', default_source) if isinstance(msg, dict) else default_source
            return CMMessage(content=content, source=source)
    
    @staticmethod
    def create_cm_result(
        messages: List[CMMessage],
        status: Literal["running", "completed", "terminated"] = STATUS_COMPLETED,
        termination_reason: Optional[str] = None
    ) -> CMResult:
        """Create CMResult with consistent metadata (consolidates utils.collect logic)."""
        metadata = CMMetadata(
            status=status,
            last_agent=messages[-1].source if messages else None,
            conversation_history=messages,  # Pass the actual CMMessage objects
            total_turns=len(messages),
            termination_reason=termination_reason
        )
        
        return CMResult(
            messages=messages,
            last_response=messages[-1].content if messages else None,
            last_agent=messages[-1].source if messages else None,
            metadata=metadata
        )
    
    @staticmethod
    def extract_message_content(msg: Union[BaseChatMessage, Dict[str, Any], Any]) -> str:
        """Extract content from any message format consistently."""
        if hasattr(msg, 'content'):
            return getattr(msg, 'content', '')
        elif isinstance(msg, dict) and 'content' in msg:
            return msg['content']
        else:
            return str(msg)
    
    @staticmethod
    def extract_message_source(msg: Union[BaseChatMessage, Dict[str, Any], Any], default: str = DEFAULT_UNKNOWN_SOURCE) -> str:
        """Extract source from any message format consistently."""
        if hasattr(msg, 'source'):
            return getattr(msg, 'source', default) or default
        elif isinstance(msg, dict) and 'source' in msg:
            return msg['source']
        else:
            return default


# Global instance for convenience
_message_converter = MessageConverter()

def get_message_converter() -> MessageConverter:
    """Get the global message converter instance."""
    return _message_converter
