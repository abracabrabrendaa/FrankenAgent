#!/usr/bin/env python3
"""
CrewAI Node Type Plugin
Simplest possible integration of CrewAI as a node type
"""

from typing import Dict, Any, Callable
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.tools.logging.core.manager import get_logger

logger = get_logger()

class CrewAINodePlugin(NodeTypePlugin, UniversalUtilitiesMixin2):
    """Plugin for creating CrewAI node functions"""
    
    @property
    def name(self) -> str:
        return "crewai"
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a CrewAI node function"""
        
        async def crewai_node(state: Dict[str, Any]) -> Dict[str, Any]:
            # Get crew configuration from node config
            crew_config = (node_config.config or {}).get("crew", {})
            
            # Create crew from configuration
            crew = self._create_crew(crew_config)
            
            # Execute crew with workflow inputs
            result = crew.kickoff(inputs=state.get("inputs", {}))
            
            # Apply universal utilities (I/O mapping, debug logging, postprocess)
            updates = self.apply_universal_utilities(node_config, {"crewai_output": result}, state)
            
            return updates
        
        return crewai_node
    
    def _create_crew(self, crew_config: Dict[str, Any]):
        """Create CrewAI crew from configuration"""
        try:
            from crewai import Crew, Agent, Task, Process
            
            # Create agents
            agents = []
            for agent_config in crew_config.get("agents", []):
                agent = Agent(
                    role=agent_config["role"],
                    goal=agent_config["goal"],
                    backstory=agent_config.get("backstory", ""),
                    verbose=crew_config.get("verbose", True)
                )
                agents.append(agent)
            
            # Create tasks
            tasks = []
            for task_config in crew_config.get("tasks", []):
                task = Task(
                    description=task_config["description"],
                    agent=agents[0] if agents else None,  # Use first agent as default
                    expected_output=task_config.get("expected_output", "")
                )
                tasks.append(task)
            
            # Create crew
            crew = Crew(
                agents=agents,
                tasks=tasks,
                process=Process.sequential,  # Default to sequential
                verbose=crew_config.get("verbose", True)
            )
            
            return crew
            
        except ImportError:
            logger.error("CrewAI not installed. Please run 'pip install crewai'")
            raise
        except Exception as e:
            logger.error(f"Failed to create CrewAI crew: {e}")
            raise 