#!/usr/bin/env python3
"""
Universal Utilities Mixin v2
Provides universal utilities to ALL node plugins through inheritance
Refactored with separated mixins and simplified helpers
"""

from typing import Dict, Any
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.mixins.input_resolution_mixin import InputResolutionMixin
from core.frameworks.langgraph.node_types.base.mixins.artifact_management_mixin import ArtifactManagementMixin
from core.frameworks.langgraph.node_types.base.mixins.io_mapping_mixin import IOMappingMixin
from core.frameworks.langgraph.node_types.base.mixins.state_management_mixin import StateManagementMixin


class UniversalUtilitiesMixin2(
    InputResolutionMixin,
    ArtifactManagementMixin,
    IOMappingMixin,
    StateManagementMixin
):
    """Mixin that provides universal utilities to ALL node plugins - Refactored v2"""
    
    def apply_universal_utilities(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Apply ALL universal utilities to node result"""
        
        # Apply I/O mapping utility - maps result/state to declared outputs
        result = self._apply_io_mapping(node_config, result, state)
        
        # Apply allow-list enforcement (deny-by-default)
        result = self._apply_allow_list_check(node_config, result)
        
        # Apply shape validation on reused keys
        result = self._apply_shape_validation(node_config, result, state)
        
        # Apply artifact storage (default enabled) - do this first to reduce size
        result = self._apply_artifact_storage(node_config, result, state)
        
        # Apply state size cap (after artifactization to check final size)
        result = self._apply_state_size_cap(node_config, result, state)
        
        # Apply debug output mapping utility
        result = self._apply_debug_output_mapping(node_config, result, state)
        
        # Apply diff tracking
        result = self._apply_diff_tracking(node_config, result, state)
        
        # Future utilities can be added here:
        # result = self._apply_caching(node_config, result, state)
        # result = self._apply_monitoring(node_config, result, state)
        
        return result
