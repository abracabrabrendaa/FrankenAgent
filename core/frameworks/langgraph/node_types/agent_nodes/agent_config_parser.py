#!/usr/bin/env python3
"""
Agent Configuration Parser
Parses and validates agent configurations from workflow nodes
"""

import logging
from typing import Dict, Any, Tuple, Union
from core.config.global_agent_config import get_global_config
from config.config import merge_agent_configs

logger = logging.getLogger(__name__)

# Constants for config splitting
BASE_AGENT_ALLOWED = {"name", "role", "goal", "backstory"}
LLM_RUNTIME_KEYS = {
    "provider", "model", "temperature", "top_p", "max_tokens",
    "api_key", "base_url", "tools", "tool_choice", "system",
    "stop", "frequency_penalty", "presence_penalty", "timeout_s",
    "seed", "top_k"
}

def split_agent_init_and_runtime(cfg: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Split merged agent config into BaseAgent init args vs LLM/runtime config.
    
    Args:
        cfg: Merged configuration from global → workflow → node inheritance
        
    Returns:
        Tuple of (init_args, runtime_config) where:
        - init_args: Only keys valid for BaseAgent.__init__
        - runtime_config: LLM/runtime keys for inference layer
    """
    init_args = {k: v for k, v in cfg.items() if k in BASE_AGENT_ALLOWED}
    runtime = {k: v for k, v in cfg.items() if k in LLM_RUNTIME_KEYS or k not in BASE_AGENT_ALLOWED}
    
    logger.debug(f"Config split for agent: init_args={list(init_args.keys())}, runtime={list(runtime.keys())}")
    return init_args, runtime

def parse_agent_config(agent_config: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Parse agent config from workflow JSON.
    Supports both old format ("DesignerAgent") and new format ({"type": "master", "name": "DesignerAgent"})
    
    Args:
        agent_config: Either a string (old format) or dict (new format)
        
    Returns:
        Dict with parsed agent configuration
        
    Examples:
        parse_agent_config("DesignerAgent") 
        # Returns: {"type": "agent", "name": "DesignerAgent"}
        
        parse_agent_config({"type": "master", "name": "DesignerAgent", "config": {...}})
        # Returns: {"type": "master", "name": "DesignerAgent", "config": {...}}
    """
    if isinstance(agent_config, str):
        # Old format: "DesignerAgent" -> {"type": "agent", "name": "DesignerAgent"}
        logger.debug(f"Parsing old format agent config: {agent_config}")
        return {
            "type": "agent",
            "name": agent_config,
            "config": {}
        }
    elif isinstance(agent_config, dict):
        # New format: {"type": "master", "name": "DesignerAgent", "config": {...}}
        logger.debug(f"Parsing new format agent config: {agent_config}")
        
        # Validate required fields
        if "name" not in agent_config:
            raise ValueError(f"Agent config missing required 'name' field: {agent_config}")
        
        # Set defaults for optional fields
        parsed_config = {
            "type": agent_config.get("type", "agent"),
            "name": agent_config["name"],
            "config": agent_config.get("config", {})
        }
        
        return parsed_config
    else:
        raise ValueError(f"Invalid agent config type {type(agent_config)}: {agent_config}")

def get_merged_agent_config(agent_config: Dict[str, Any], workflow_config: Dict[str, Any] = {}) -> Dict[str, Any]:
    """
    Get merged agent configuration with 3-tier inheritance: global → workflow → node
    
    Args:
        agent_config: Parsed agent configuration from node
        workflow_config: Optional workflow-level agent configuration
        
    Returns:
        Merged configuration with inheritance applied
    """
    global_config_manager = get_global_config()
    
    # Get global config for this agent
    agent_name = agent_config["name"]
    agent_type = agent_config["type"]
    global_config = global_config_manager.get_agent_config(agent_name, agent_type)
    
    # Get workflow config (if provided)
    workflow_agent_config = {}
    if workflow_config and "agents" in workflow_config:
        workflow_agent_config = workflow_config["agents"].get(agent_name, {})
    
    # Get node config
    node_config = agent_config.get("config", {})
    
    # Merge with inheritance: global → workflow → node
    merged_config = merge_agent_configs(global_config, workflow_agent_config, node_config)
    
    logger.debug(f"Merged config for {agent_name}: global={global_config}, workflow={workflow_agent_config}, node={node_config}, final={merged_config}")
    
    return merged_config

def resolve_agent_runtime_config(agent_name: str, workflow_cfg: dict, node_cfg: dict | None = None) -> dict:
    """
    Returns merged runtime config for an agent with precedence:
    global < workflow.agents[agent] < node.agent.config
    Only returns runtime keys relevant to LLM/tooling.
    """
    global_cfg = get_global_config().get_agent_config(agent_name, agent_type="master")  # or "generated"
    wf_cfg = (workflow_cfg.get("agents", {}) or {}).get(agent_name, {}) or {}
    node_cfg = (node_cfg or {}).get("config", {}) or {}

    def pick(d: dict) -> dict:
        # keep only runtime/LLM keys; extend as needed
        keys = {
            "provider", "model", "temperature", "max_tokens",
            "top_p", "top_k", "frequency_penalty", "presence_penalty",
            "stop", "timeout_s", "seed"
        }
        return {k: v for k, v in d.items() if k in keys}

    merged = {}
    merged.update(pick(global_cfg))
    merged.update(pick(wf_cfg))
    merged.update(pick(node_cfg))
    return merged

def validate_agent_config(agent_config: Dict[str, Any]) -> bool:
    """
    Validate agent configuration
    
    Args:
        agent_config: Parsed agent configuration
        
    Returns:
        True if valid, raises ValueError if invalid
    """
    required_fields = ["name"]
    for field in required_fields:
        if field not in agent_config:
            raise ValueError(f"Agent config missing required field '{field}': {agent_config}")
    
    # Validate agent type
    valid_types = ["agent", "master", "generated", "custom"]
    agent_type = agent_config.get("type", "agent")
    if agent_type not in valid_types:
        raise ValueError(f"Invalid agent type '{agent_type}'. Valid types: {valid_types}")
    
    return True 