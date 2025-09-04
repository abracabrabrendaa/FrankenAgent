#!/usr/bin/env python3
from __future__ import annotations

import time
import uuid
from typing import Dict, Any, Optional, AsyncGenerator, Literal

from langgraph.types import Command
from langchain_core.runnables import RunnableConfig

from core.workflows.main.utils.workflow_config import WorkflowConfigLoader
from core.workflows.utils.ids import new_execution, exec_scope, bump_attempt

from .checkpoint import CheckpointerProvider
from .graph_factory import GraphFactory
from .lifecycle import LifecycleEmitter, LoggerSink


Mode = Literal["run", "stream"]


class LGRunnerV2:
    """Orchestrate start/stream/resume with clean boundaries - DRY version."""

    def __init__(
        self,
        db_path: str = ".lg_ckpt.sqlite3",
        lifecycle: Optional[LifecycleEmitter] = None,
        tool_registrar=None,
    ):
        self._ckpt = CheckpointerProvider(db_path)
        self._loader = WorkflowConfigLoader()
        self._lifecycle = lifecycle or LifecycleEmitter(LoggerSink())
        self._graph_factory = GraphFactory(self._loader, tool_registrar=tool_registrar)

    async def _ensure_new_thread(self, graph, tid: str) -> None:
        state = await graph.aget_state(config={"configurable": {"thread_id": tid}})
        if state and (state.values or state.next):
            raise RuntimeError(f"Thread '{tid}' already exists; call resume()")

    async def _ensure_resumable_thread(self, graph, tid: str):
        state = await graph.aget_state(config={"configurable": {"thread_id": tid}})
        if not state:
            raise RuntimeError(f"No state for thread '{tid}'. Did you start it?")
        return state

    def _ensure_tools_available(self, cfg) -> None:
        tool_names = set()
        for node in cfg.iter_nodes():
            if getattr(node, "node_type", "") == "tool" and getattr(node, "tool", None):
                tool_names.add(node.tool)
        
        if tool_names:
            # Use the integrated registry with dynamic loading
            from core.frameworks.langgraph.node_types.tool_nodes.task_tools.workflow_task_registry import get_workflow_task_registry
            registry = get_workflow_task_registry()
            registry.ensure_tools_registered(tool_names)

    def _prepare_inputs(self, inputs: Dict[str, Any], workflow_name: str, tid: str, ids) -> Dict[str, Any]:
        return {
            **inputs,
            "workflow_name": workflow_name,
            "thread_id": tid,
            "execution_id": ids.execution_id,
            "attempt": ids.attempt,
        }

    def _extract_metadata(self, cfg) -> Dict[str, Any]:
        return {
            "node_count": len(getattr(cfg, "nodes", []) or []),
            "description": getattr(cfg, "description", None) or "No description provided",
            "version": str(getattr(cfg, "version", None) or "1.0"),
        }

    def _complete_lifecycle(self, workflow_name: str, tid: str, duration_ms: int, final_state: Dict[str, Any]) -> None:
        is_interrupted = bool(isinstance(final_state, dict) and final_state.get("__interrupt__"))
        if is_interrupted:
            self._lifecycle.pending(workflow_name, tid, {"duration_ms": duration_ms, "final_state": final_state})
        else:
            self._lifecycle.end(workflow_name, tid, True, {"duration_ms": duration_ms})

    async def _execute_with_hitl(self, graph, inputs: Dict[str, Any], tid: str) -> AsyncGenerator[Dict[str, Any], None]:
        """HITL execution logic"""
        print("🚀 Using HITL Gate System with Streaming Driver")
        try:
            from core.frameworks.langgraph.hitl.driver_streaming import HitlStreamDriver
            from core.frameworks.langgraph.hitl.io_cli import CliHitlIO
            
            io = CliHitlIO()
            driver = HitlStreamDriver(graph, io, tid)
            
            async for result in driver.run(inputs):
                if result:
                    yield result
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise

    async def _execute_direct(self, graph, inputs: Dict[str, Any], tid: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Direct execution logic"""
        lg_config: RunnableConfig = {"configurable": {"thread_id": tid}}
        async for state in graph.astream(inputs, config=lg_config):
            yield state

    async def _execute_workflow(
        self,
        workflow_name: str,
        inputs: Dict[str, Any],
        *,
        thread_id: Optional[str],
        interrupt_before=None,
        interrupt_after=None,
        streaming: bool = False,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Shared execution logic for both run and stream"""
        tid = thread_id or f"{workflow_name}-{uuid.uuid4()}"
        ids = new_execution()
        start_ts = time.time()

        prepared_inputs = self._prepare_inputs(inputs, workflow_name, tid, ids)
        cfg = self._graph_factory.load_config(workflow_name)
        self._ensure_tools_available(cfg)
        meta = self._extract_metadata(cfg)

        self._lifecycle.start(workflow_name, tid, meta)

        final_state: Dict[str, Any] = {}
        with exec_scope(ids):
            async with self._ckpt.open() as ckpt:
                graph = self._graph_factory.build(cfg, checkpointer=ckpt, interrupt_before=interrupt_before, interrupt_after=interrupt_after)
                await self._ensure_new_thread(graph, tid)
                
                # Choose execution strategy
                if prepared_inputs.get("_enable_hitl_cli", False):
                    async for state in self._execute_with_hitl(graph, prepared_inputs, tid):
                        final_state = state
                        if streaming:
                            yield state
                else:
                    async for state in self._execute_direct(graph, prepared_inputs, tid):
                        final_state = state
                        if streaming:
                            yield state

        duration_ms = int((time.time() - start_ts) * 1000)
        self._complete_lifecycle(workflow_name, tid, duration_ms, final_state)
        
        if not streaming:
            yield final_state

    async def run(
        self,
        workflow_name: str,
        inputs: Dict[str, Any],
        *,
        thread_id: Optional[str] = None,
        interrupt_before=None,
        interrupt_after=None,
    ) -> Dict[str, Any]:
        """Execute workflow and return final state"""
        final_state: Dict[str, Any] = {}
        async for state in self._execute_workflow(workflow_name, inputs, thread_id=thread_id, interrupt_before=interrupt_before, interrupt_after=interrupt_after, streaming=False):
            final_state = state
        return final_state

    async def stream(
        self,
        workflow_name: str,
        inputs: Dict[str, Any],
        *,
        thread_id: Optional[str] = None,
        interrupt_before=None,
        interrupt_after=None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute workflow and stream all states"""
        async for state in self._execute_workflow(workflow_name, inputs, thread_id=thread_id, interrupt_before=interrupt_before, interrupt_after=interrupt_after, streaming=True):
            yield state

    async def resume(self, workflow_name: str, thread_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Resume an interrupted workflow execution"""
        cfg = self._graph_factory.load_config(workflow_name)
        ids = bump_attempt()
        with exec_scope(ids):
            async with self._ckpt.open() as ckpt:
                graph = self._graph_factory.build(cfg, checkpointer=ckpt)
                await self._ensure_resumable_thread(graph, thread_id)
                result = await graph.ainvoke(Command(resume=payload), config={"configurable": {"thread_id": thread_id}})
                return result
