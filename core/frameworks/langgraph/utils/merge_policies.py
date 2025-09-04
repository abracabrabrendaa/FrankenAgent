#!/usr/bin/env python3
"""
Merge Policies - Handles per-key merge policies and state diff application.
"""

from typing import Dict, Any
from core.tools.logging.core.manager import get_logger


# DELETE sentinel for explicit key removal
DELETE = object()


# Per-key policies for RSS workflow
RSS_MERGE_POLICIES = {
    "rss_entries": "replace",           # Clean replaces raw
    "tagged_articles": "replace",       # Parser replaces cleaned
    "summaries": "dict_merge",          # Merge by article ID
    "filtered_article_ids": "replace",  # New filter replaces old
    "current_cluster_name": "replace",  # Single value
    "_tee_jobs": "delete",              # Ephemeral cleanup
    "_tee_next": "delete",              # Ephemeral cleanup
    "_effects": "delete",               # Ephemeral cleanup
    "_artifact_refs": "dict_merge",     # Accumulate artifact refs
    "_node_diffs": "dict_merge",        # Accumulate node diffs
}

# Per-key policies for Agent Creation workflow
AGENT_CREATION_MERGE_POLICIES = {
    "agent_spec": "replace",            # Latest spec wins
    "code": "replace",                  # Latest code wins
    "verdict": "replace",               # Latest QA verdict
    "refinement_notes": "list_append",  # Accumulate notes
    "_artifact_refs": "dict_merge",     # Accumulate artifact refs
    "_node_diffs": "dict_merge",        # Accumulate node diffs
}

# Global underscore policy (ephemeral by convention)
UNDERSCORE_POLICY = "delete"

# Per-key policies for Test Effects workflow
TEST_EFFECTS_MERGE_POLICIES = {
    "result": "replace",                    # Latest result wins
    "summary_md": "replace",                # Latest summary wins
    "article_count": "replace",             # Latest count wins
    "current_cluster_name": "replace",      # Latest cluster name wins
    "_effects": "delete",                   # Ephemeral cleanup
    "_artifact_refs": "dict_merge",         # Accumulate artifact refs
    "_node_diffs": "dict_merge",            # Accumulate node diffs
}

# Policy registry for different workflow types
POLICY_REGISTRY = {
    "rss": RSS_MERGE_POLICIES,
    "agent_creation": AGENT_CREATION_MERGE_POLICIES,
    "test_effects": TEST_EFFECTS_MERGE_POLICIES,
}


def get_merge_policies(workflow_type: str) -> Dict[str, str]:
    """Get merge policies for a workflow type."""
    return POLICY_REGISTRY.get(workflow_type, {})


def apply_diff(state: Dict[str, Any], diff: Dict[str, Any], policies: Dict[str, str]) -> Dict[str, Any]:
    """Apply diff with per-key merge policies and strict underscore policy."""
    result = state.copy()
    logger = get_logger()
    
    for key, value in diff.items():
        if value is DELETE:
            result.pop(key, None)
            logger.emit("debug", message=f"Deleted key: {key}", category="merge_policies")
            continue
            
        # Apply underscore policy first (ephemeral by convention)
        if key.startswith('_') and key not in policies:
            policy = UNDERSCORE_POLICY
            logger.emit("debug", message=f"Applying underscore policy to {key}", category="merge_policies")
        else:
            policy = policies.get(key, "replace")
        
        if policy == "replace":
            result[key] = value
            logger.emit("debug", message=f"Replaced key: {key}", category="merge_policies")
        elif policy == "dict_merge":
            existing = result.get(key, {}) or {}
            if not isinstance(existing, dict):
                logger.emit("warning", message=f"Expected dict for {key}, got {type(existing)}", category="merge_policies")
                existing = {}
            if not isinstance(value, dict):
                logger.emit("warning", message=f"Expected dict value for {key}, got {type(value)}", category="merge_policies")
                value = {}
            result[key] = {**existing, **value}
            logger.emit("debug", message=f"Dict merged key: {key}", category="merge_policies")
        elif policy == "list_append":
            existing = result.get(key, []) or []
            if not isinstance(existing, list):
                logger.emit("warning", message=f"Expected list for {key}, got {type(existing)}", category="merge_policies")
                existing = []
            if isinstance(value, list):
                result[key] = existing + value
            else:
                result[key] = existing + [value]
            logger.emit("debug", message=f"List appended key: {key}", category="merge_policies")
        elif policy == "delete":
            result.pop(key, None)
            logger.emit("debug", message=f"Deleted key: {key} (policy)", category="merge_policies")
        else:
            logger.emit("warning", message=f"Unknown merge policy '{policy}' for key '{key}', using replace", category="merge_policies")
            result[key] = value
    
    return result


def validate_merge_policies(policies: Dict[str, str]) -> None:
    """Validate merge policy configuration."""
    valid_policies = {"replace", "dict_merge", "list_append", "delete"}
    
    for key, policy in policies.items():
        if policy not in valid_policies:
            raise ValueError(f"Invalid merge policy '{policy}' for key '{key}'. Valid policies: {valid_policies}")


def create_workflow_policies(workflow_config: Dict[str, Any]) -> Dict[str, str]:
    """Create merge policies for a workflow based on its configuration."""
    workflow_type = workflow_config.get("merge_policies", "default")
    
    if workflow_type in POLICY_REGISTRY:
        return POLICY_REGISTRY[workflow_type].copy()
    
    # Default policies for unknown workflow types
    return {
        "_artifact_refs": "dict_merge",
        "_node_diffs": "dict_merge",
    }


def sweep_ephemeral_keys(state: Dict[str, Any], policies: Dict[str, str]) -> Dict[str, Any]:
    """Sweep all underscore-prefixed ephemeral keys from state."""
    result = state.copy()
    swept_keys = []
    
    for key in list(result.keys()):
        if key.startswith('_') and key not in policies:
            result.pop(key)
            swept_keys.append(key)
    
    if swept_keys:
        get_logger().emit("debug", message=f"Swept ephemeral keys: {swept_keys}", category="merge_policies")
    
    return result
