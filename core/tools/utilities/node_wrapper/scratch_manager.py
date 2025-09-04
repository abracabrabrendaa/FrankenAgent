#!/usr/bin/env python3
"""
Scratch Manager
Handles scratch namespace for node-private data
"""

from datetime import datetime
from typing import Dict, Any


class ScratchManager:
    """Handles scratch namespace management"""
    
    def build_scratch_updates(self, node_name: str, result: Dict[str, Any], 
                            node_type: str, node_config) -> Dict[str, Any]:
        """Build scratch namespace updates"""
        updates = {}
        
        # Add to scratch unless disabled. DEFAULT: agents True, tools False.
        record_scratch_default = (node_type not in ["tool", "router"])
        record_scratch = record_scratch_default
        
        if hasattr(node_config, 'config') and node_config.config is not None:
            record_scratch = node_config.config.get('record_scratch', record_scratch_default)
        
        if record_scratch:
            updates["scratch"] = {
                node_name: {
                    "result": result,
                    "executed_at": datetime.now().isoformat(),
                    "node_type": node_type
                }
            }
        
        return updates
