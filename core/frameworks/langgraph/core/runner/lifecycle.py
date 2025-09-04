#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, Protocol


@dataclass
class LifecyclePayload:
    workflow_name: str
    workflow_id: str
    meta: Dict[str, Any]


class LifecycleSink(Protocol):
    def emit(self, event: str, payload: Dict[str, Any]) -> None: ...


class LoggerSink:
    def __init__(self):
        from core.tools.logging.core.manager import get_logger
        self._log = get_logger()

    def emit(self, event: str, payload: Dict[str, Any]) -> None:
        self._log.emit(event, **payload)


class LifecycleEmitter:
    def __init__(self, sink: LifecycleSink):
        self._sink = sink

    def start(self, workflow_name: str, workflow_id: str, meta: Dict[str, Any]) -> None:
        self._sink.emit("workflow_start", {"workflow_name": workflow_name, "workflow_id": workflow_id, **meta})

    def pending(self, workflow_name: str, workflow_id: str, meta: Dict[str, Any]) -> None:
        self._sink.emit("workflow_pending", {"workflow_name": workflow_name, "workflow_id": workflow_id, **meta})

    def end(self, workflow_name: str, workflow_id: str, success: bool, meta: Dict[str, Any]) -> None:
        self._sink.emit("workflow_end", {"workflow_name": workflow_name, "workflow_id": workflow_id, "success": success, **meta})

    def error(self, workflow_name: str, workflow_id: str, err: str, meta: Dict[str, Any]) -> None:
        self._sink.emit("error", {"workflow_name": workflow_name, "workflow_id": workflow_id, "error_message": err, **meta})


