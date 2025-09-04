#!/usr/bin/env python3
"""
Cluster Processor Tool - Simple cluster processing operations
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.transformation_registry import DataTransformationRegistry


class ClusterProcessorTool:
    """Simple cluster processing operations"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
        self.registry = None
    
    def _get_registry(self) -> DataTransformationRegistry:
        """Get or create transformation registry instance"""
        if not self.registry:
            self.registry = DataTransformationRegistry()
        return self.registry
    
    async def process_cluster(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process cluster data using transformation registry"""
        iteration_count = data.get("iteration_count", 0)
        cluster_queue = data.get("cluster_queue", [])
        search_clusters = data.get("search_clusters", {})
        rss_entries = data.get("rss_entries", [])
        
        if iteration_count >= len(cluster_queue):
            return {
                "error": f"Iteration count {iteration_count} out of range for cluster queue",
                "parsed_entries": [],
                "current_cluster_name": None,
                "current_cluster_terms": []
            }
        
        current_cluster_name = cluster_queue[iteration_count]
        
        # Get search terms for current cluster
        clusters = search_clusters.get("clusters", {})
        current_cluster_terms = clusters.get(current_cluster_name, [])
        
        # Clean RSS entries using transformation registry
        registry = self._get_registry()
        clean_func = registry.get_transformation("clean_rss_entries")
        processed_entries = clean_func(rss_entries) if clean_func else rss_entries
        
        return {
            "parsed_entries": processed_entries,
            "current_cluster_name": current_cluster_name,
            "current_cluster_terms": current_cluster_terms,
            "current_index": iteration_count
        } 