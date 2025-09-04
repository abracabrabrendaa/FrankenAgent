#!/usr/bin/env python3
"""
Artifact Management Mixin
Handles artifact storage and structure-aware artifactization
"""

import json
from typing import Dict, Any, Optional
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.tools.logging.core.manager import get_logger
from core.frameworks.langgraph.utils.artifact_store import UnifiedArtifactStore


class ArtifactManagementMixin:
    """Mixin for managing artifact storage and retrieval"""
    
    def _apply_artifact_storage(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Move large data to artifacts, store refs in state (default enabled)"""
        config = node_config.config or {}
        
        # Get list of keys to artifact from config
        artifact_keys = config.get("artifact_keys", [])
        
        if not artifact_keys:
            return result
        
        # Get threshold from config (default 1000 bytes)
        # First try node-level config, then workflow-level config, then default
        workflow_config = state.get("_workflow_config", {})
        workflow_threshold = workflow_config.get("threshold_bytes", 1000)
        threshold = config.get("artifact_threshold", workflow_threshold)
        if threshold == 0:  # Disabled
            return result
        
        artifact_store = UnifiedArtifactStore()
        artifact_refs = state.get("_artifact_refs", {})
        
        # Process ALL keys in result, but only artifactize the ones in artifact_keys
        for key, value in result.items():
            # Only process keys that are in the artifact_keys list
            if key not in artifact_keys:
                continue
                
            try:
                if isinstance(value, (list, dict)):
                    # Check if container is large enough to artifactize
                    container_size = len(json.dumps(value, default=str).encode())
                    if container_size > threshold:
                        # Artifactize entire container
                        artifact_id = artifact_store.put_text(json.dumps(value, default=str), category="general")
                        artifact_refs[key] = artifact_id
                        result[key] = f"artifact://{artifact_id}"
                elif isinstance(value, str):
                    # Check if string is large enough to artifactize
                    str_size = len(value.encode())
                    if str_size > threshold:
                        # Artifactize string
                        artifact_id = artifact_store.put_text(value, category="general")
                        artifact_refs[key] = artifact_id
                        result[key] = f"artifact://{artifact_id}"
            except Exception as e:
                # Log error but don't fail the workflow
                get_logger().emit("error", message=f"Failed to artifactize {key}", category="artifact_storage", 
                          node_name=node_config.name, key=key, error=str(e))
        
        if artifact_refs:
            result["_artifact_refs"] = artifact_refs
        
        return result
    

