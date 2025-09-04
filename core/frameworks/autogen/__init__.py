"""
AutoGen compatibility module.

This module provides AutoGen-compatible interfaces and utilities.
"""

from core.frameworks.autogen.comms.messages import TextMessage, BaseChatMessage, BaseAgentEvent, ThoughtEvent
from core.frameworks.autogen.core.response import Response
from core.frameworks.autogen.base.task import TaskResult, TaskRunner
from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.comms.message_converter import get_message_converter, MessageConverter
from core.frameworks.autogen.base.types import CMMessage, CMMetadata, CMResult
from core.frameworks.autogen.collaboration.constants import (
    PUMP_INTERVAL_MS,
    DEFAULT_INTERVAL_MS,
    DEFAULT_SOURCE,
    DEFAULT_UNKNOWN_SOURCE,
    STATUS_RUNNING,
    STATUS_COMPLETED,
    STATUS_TERMINATED
)

__all__ = [
    "TextMessage",
    "BaseChatMessage", 
    "BaseAgentEvent",
    "ThoughtEvent",
    "Response",
    "TaskResult",
    "TaskRunner",
    "CancellationToken",
    "get_message_converter",
    "MessageConverter",
    "CMMessage",
    "CMMetadata", 
    "CMResult",
    "PUMP_INTERVAL_MS",
    "DEFAULT_INTERVAL_MS",
    "DEFAULT_SOURCE",
    "DEFAULT_UNKNOWN_SOURCE",
    "STATUS_RUNNING",
    "STATUS_COMPLETED",
    "STATUS_TERMINATED"
]
