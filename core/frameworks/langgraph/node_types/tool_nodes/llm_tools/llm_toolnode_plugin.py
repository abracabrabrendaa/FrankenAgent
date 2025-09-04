#!/usr/bin/env python3
"""
LLM ToolNode Plugin - LangGraph ToolNode integration for LLM tool-calling
Uses LangGraph's prebuilt ToolNode for LLM-driven tool execution
"""

from typing import Dict, Any, Callable, List, Optional
from langchain_core.tools import BaseTool
from langchain_core.messages import BaseMessage, AIMessage, ToolMessage
from langgraph.prebuilt import ToolNode
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.tool_nodes.llm_tools.llm_tool_registry import get_llm_tool_registry
from core.tools.logging.core.manager import get_logger
from core.tools.logging.core.decorators import log_node_events_async

logger = get_logger()

class LLMToolNodePlugin(NodeTypePlugin):
    """Node type for LLM tool-calling using LangGraph's ToolNode"""
    
    @property
    def name(self) -> str:
        return "llm_toolnode"
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create an LLM ToolNode function that executes LangChain tools"""
        
        @log_node_events_async(node_config.name)
        async def llm_toolnode_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            """
            LLM ToolNode function that processes AIMessage.tool_calls using LangGraph's ToolNode
            
            Expected state structure:
            - messages: List[BaseMessage] (required for ToolNode)
            - tool_names: List[str] (optional, specific tools to use)
            """
            try:
                # Extract tool configuration
                tool_config = getattr(node_config, 'config', None) or {}
                tool_names = tool_config.get('tool_names', [])
                
                # Get the LLM tool registry
                registry = get_llm_tool_registry()
                
                # Get tools for this node
                if tool_names:
                    # Use specific tools
                    tools = registry.get_tools_for_llm(tool_names)
                else:
                    # Use all available tools
                    tools = registry.get_tools_for_llm()
                
                if not tools:
                    logger.warning(f"No LLM tools available for node {node_config.name}")
                    return {"messages": state.get("messages", [])}
                
                # Create ToolNode with the tools
                tool_node = ToolNode(tools)
                
                # Ensure messages are in the state
                messages = state.get("messages", [])
                if not messages:
                    logger.warning(f"No messages found in state for node {node_config.name}")
                    return {"messages": []}
                
                # Check if the last message has tool calls
                last_message = messages[-1] if messages else None
                if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
                    logger.info(f"No tool calls found in last message for node {node_config.name}")
                    return {"messages": messages}
                
                # Execute the ToolNode
                logger.info(f"Executing ToolNode with {len(tools)} tools for node {node_config.name}")
                result = await tool_node.ainvoke({"messages": messages})
                
                # Return the updated messages
                return {"messages": result["messages"]}
                
            except Exception as e:
                logger.error(f"Error in LLM ToolNode {node_config.name}: {e}")
                # Return error message
                error_message = ToolMessage(
                    content=f"Error executing tools: {str(e)}",
                    tool_call_id="error"
                )
                return {
                    "messages": state.get("messages", []) + [error_message]
                }
        
        return llm_toolnode_function
