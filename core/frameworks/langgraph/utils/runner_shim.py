#!/usr/bin/env python3
"""
Runner Shim - Central place for applying diffs with merge policies after each node run.
"""

from typing import Dict, Any
from core.tools.logging.core.manager import get_logger
from core.frameworks.langgraph.utils.merge_policies import apply_diff, get_merge_policies, sweep_ephemeral_keys


def apply_node_diff(state: Dict[str, Any], diff: Dict[str, Any], workflow_config: Dict[str, Any]) -> Dict[str, Any]:
    """Apply node diff with merge policies and ephemeral key sweep."""
    logger = get_logger()
    
    # Get merge policies for workflow type
    workflow_type = workflow_config.get("merge_policies", "default")
    policies = get_merge_policies(workflow_type)
    
    logger.emit("debug", message=f"Applying diff with policies for workflow type: {workflow_type}", 
               category="runner_shim", diff_keys=list(diff.keys()))
    
    # Apply diff with merge policies
    result = apply_diff(state, diff, policies)
    
    # Sweep ephemeral keys
    result = sweep_ephemeral_keys(result, policies)
    
    logger.emit("debug", message=f"Applied diff successfully", 
               category="runner_shim", state_keys=list(result.keys()))
    
    return result


def validate_workflow_config(workflow_config: Dict[str, Any]) -> None:
    """Validate workflow configuration for state management."""
    logger = get_logger()
    
    # Check for required state management config
    if "merge_policies" not in workflow_config:
        logger.emit("warning", message="No merge_policies specified in workflow config, using default", 
                   category="runner_shim")
    
    # Validate artifact storage config
    artifact_config = workflow_config.get("artifact_storage", {})
    if artifact_config.get("enabled", False):
        threshold = artifact_config.get("threshold_bytes", 1000)
        if not isinstance(threshold, int) or threshold < 0:
            raise ValueError(f"Invalid artifact_threshold: {threshold}")
    
    # Validate state size cap
    max_size = workflow_config.get("max_state_size", 50000)
    if not isinstance(max_size, int) or max_size <= 0:
        raise ValueError(f"Invalid max_state_size: {max_size}")
    
    logger.emit("debug", message="Workflow config validated successfully", 
               category="runner_shim", config_keys=list(workflow_config.keys()))
