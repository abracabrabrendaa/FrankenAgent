#!/usr/bin/env python3
"""
Cluster Preparer Tool - Simple cluster preparation operations
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.transformation_registry import DataTransformationRegistry


class ClusterPreparerTool:
    """Simple cluster preparation operations"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.registry = None
    
    def _get_registry(self) -> DataTransformationRegistry:
        """Get or create transformation registry instance"""
        if not self.registry:
            self.registry = DataTransformationRegistry()
        return self.registry
    
    async def prepare_clusters(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare cluster data using transformation registry"""
        search_clusters = data.get("search_clusters", {})
        clusters = search_clusters.get("clusters", {})
        defaults = data.get("defaults", {})
        
        if not clusters:
            return {
                "cluster_names": [],
                "total_clusters": 0,
                "current_index": 0,
                "iteration_count": 0
            }
        
        registry = self._get_registry()
        
        # Extract cluster names using existing transformation
        extract_keys_func = registry.get_transformation("extract_keys")
        cluster_names = extract_keys_func(clusters) if extract_keys_func else list(clusters.keys())
        
        # Validate and provide defaults
        validate_list_func = registry.get_transformation("validate_list")
        if validate_list_func:
            cluster_names = validate_list_func(cluster_names)
        if cluster_names is None:
            cluster_names = []
        
        current_index = defaults.get("current_index", 0)
        total_clusters = len(cluster_names)
        
        result = {
            "cluster_names": cluster_names,
            "total_clusters": total_clusters,
            "current_index": current_index,
            "iteration_count": 0  # Initialize iteration count
        }
        
        # Pass through all other data
        for key, value in data.items():
            if key not in ["cluster_names", "total_clusters", "current_index", "iteration_count"]:
                result[key] = value
        
        return result 