#!/usr/bin/env python3
"""
AutoGen Port Plugin - Node type plugin for AutoGen port integration - to integrate autogen into langgraph workflows
"""

from typing import Dict, Any, Callable
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.tools.logging.utils.tokentracking import TokenTrackingOrchestrator
from core.workflows.main.ports.autogen_port import AutoGenPort

class AutoGenPortPlugin(UniversalUtilitiesMixin2, NodeTypePlugin):
    """Node type plugin for AutoGen port integration"""
    
    def __init__(self):
        super().__init__()
        self._defaults = TokenTrackingOrchestrator()
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function that uses AutoGen port"""
        
        # Use pre-loaded agents from workflow state
        if not node_config.agent:
            raise ValueError(f"Agent configuration missing for node {node_config.name}")
        agent_name = node_config.agent["name"]
        
        # The workflow executor should pre-load agents into the state
        # We'll get the agent from the workflow state at runtime
        
        async def node_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Prepare inputs from state
            inputs = {}
            for input_name in (node_config.inputs or []):
                if input_name in state:
                    inputs[input_name] = state[input_name]
            
            # Get agent from workflow state - the workflow executor should have pre-loaded it
            agent_key = f"agent_{agent_name}"
            if agent_key not in state:
                raise ValueError(f"Agent {agent_name} not found in workflow state. Ensure the workflow executor pre-loads agents.")
            
            agent = state[agent_key]
            
            # Execute through the agent directly - simplified AutoGenPort is for streaming only
            if hasattr(agent, 'execute'):
                raw_result = await agent.execute(inputs)
            else:
                # Fallback: create a simple message and use the port's streaming
                from core.frameworks.autogen.comms.messages import TextMessage
                message = TextMessage(content=inputs.get("content", ""), source=inputs.get("sender", "user"))
                port = AutoGenPort(agent)
                stream = port.on_messages_stream([message])
                # Collect all events from the stream
                raw_result = {"content": "", "session_id": "default", "turn_number": 0}
                async for event in stream:
                    # Handle different event types safely using getattr
                    if isinstance(event, dict):
                        content = event.get('content') or event.get('delta')
                        if content:
                            raw_result["content"] += str(content)
                    else:
                        # Use getattr with safe defaults to avoid linter warnings
                        content = getattr(event, 'content', None) or getattr(event, 'delta', None)
                        if content:
                            raw_result["content"] += str(content)
            
            # Track tokens if tracking is enabled
            self._defaults.track_tokens({
                "context": {"agent": agent_name},
                "result": raw_result
            })
            
            # Apply universal utilities (field_mapping, debug output, etc.)
            # This handles field mapping and creates the mapped outputs
            result = self.apply_universal_utilities(node_config, raw_result, state)
            
            # Return the full result - universal utilities already handle field mapping
            # and create the appropriate outputs based on the node configuration
            return result
        
        return node_function
    
    @property
    def name(self) -> str:
        return "autogen_port" 