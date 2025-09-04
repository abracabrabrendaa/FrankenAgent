"""
CrewAI engine adapter
Thin interface to run simple CrewAI crews from the unified workflow config
"""

from typing import Dict, Any, Optional, AsyncGenerator
import asyncio
from core.workflows.main.utils.workflow_config import WorkflowConfig
from core.workflows.main.engine_adapters.base import BaseEngineAdapter
from core.tools.logging.core.decorators import log_span


class CrewAIEngineAdapter(BaseEngineAdapter):
    """Execute CrewAI workflows using the unified WorkflowConfig schema.

    Expectations:
    - config.engine == "crewai"
    - config.agents: dict of agents with minimal declarative fields
      { role, goal, backstory, verbose?, allow_delegation?, tools?, tasks?[] }
    - config.tools: optional registry of tool/import mappings to attach to agents
    """

    @log_span("crewai_workflow_execution", "crewai_adapter")
    async def execute(
        self,
        config: WorkflowConfig,
        inputs: Dict[str, Any],
        goal: Optional[str] = None,
        execution_id: Optional[str] = None,
        checkpointer=None,
        timeout: float = 300.0,
        streaming_manager=None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute a CrewAI crew described by the unified config.

        Yields a single terminal result dict to match the executor contract.
        """

        try:
            # Ensure CrewAI is importable early for clear errors
            from crewai import Crew  # noqa: F401
        except ImportError as e:
            raise RuntimeError(f"CrewAI backend not installed: {e}")

        # Build Crew from unified config via the thin builder
        from core.workflows.main.crew_builder import CrewBuilder

        builder = CrewBuilder()
        crew = builder.build(config=config, inputs=inputs, goal=goal)

        # CrewAI kickoff is synchronous; run in thread to avoid blocking loop
        def _run_sync():
            return crew.kickoff()

        result = await asyncio.to_thread(_run_sync)

        terminal = {
            "task": inputs.get("task") or inputs.get("user_request") or goal or "",
            "result": result,
            "workflow_context": f"CrewAI {config.name} workflow",
            "user_request": inputs.get("user_request") or inputs.get("task") or goal or "",
        }
        yield terminal
        return


