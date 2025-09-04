#!/usr/bin/env python3
from __future__ import annotations

from typing import AsyncGenerator, Dict, Any, Protocol


class WorkflowExecutorLike(Protocol):
    async def execute(
        self,
        workflow_name: str,
        inputs: Dict[str, Any],
        *,
        checkpointer: Any,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        ...


class WorkflowExecutorAdapter:
    """
    Thin adapter over core.workflows.main.workflow_executor.WorkflowExecutor
    to present a stable execute(...) interface for the runner.
    """

    def __init__(self, loader):
        from core.workflows.main.workflow_executor import WorkflowExecutor
        self._impl = WorkflowExecutor(loader)

    async def execute(self, workflow_name: str, inputs: Dict[str, Any], *, checkpointer) -> AsyncGenerator[Dict[str, Any], None]:
        goal = inputs.get("goal")
        async for state in self._impl.execute_workflow(
            workflow_name, inputs, goal, checkpointer
        ):
            yield state


