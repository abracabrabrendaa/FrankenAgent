#!/usr/bin/env python3
"""
Global Agent Configuration Manager
Handles 3-tier configuration inheritance: global → workflow → node
"""

import json
import os
from typing import Dict, Any
from core.tools.logging.core.manager import get_logger

logger = get_logger()

class GlobalAgentConfig:
    """Manages global agent configuration with config types and inheritance"""
    
    def __init__(self, config_file: str = "config/global_agents.json"):
        self.config_file = config_file
        self.config = self._load_config()
        self.config_types = self.config.get("config_types", {})
        self.master_agents = self.config.get("master", {})
        self.generated_agents = self.config.get("generated", {})
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                logger.info(f"Loaded global agent config from {self.config_file}")
                return config
            except Exception as e:
                logger.warning(f"Could not load global agent config from {self.config_file}: {e}")
        
        # Return empty config if file doesn't exist or fails to load
        logger.warning(f"Global agent config file not found or invalid: {self.config_file}")
        return {
            "config_types": {},
            "master": {},
            "generated": {}
        }
    
    def get_agent_config(self, agent_name: str, agent_type: str = "agent") -> Dict[str, Any]:
        """Get agent configuration with inheritance"""
        # Get base config for agent type
        if agent_type == "master":
            base_config = self.master_agents.get(agent_name, {})
        elif agent_type == "generated":
            base_config = self.generated_agents.get(agent_name, {})
        else:
            base_config = {}
        
        # Apply config type if specified
        config_type_name = base_config.get("config_type", "default")
        config_type = self.config_types.get(config_type_name, {})
        
        # Merge: config_type + base_config
        merged_config = {**config_type, **base_config}
        
        # Remove config_type from final config (it's not an agent parameter)
        merged_config.pop("config_type", None)
        
        return merged_config
    
    def get_config_type(self, config_type_name: str) -> Dict[str, Any]:
        """Get a specific config type"""
        return self.config_types.get(config_type_name, {})
    
    def _save_config(self):
        """Save configuration to file"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"Saved global agent config to {self.config_file}")
        except Exception as e:
            logger.error(f"Could not save global agent config to {self.config_file}: {e}")

# Global config instance
_global_config = None

def get_global_config() -> GlobalAgentConfig:
    """Get the global agent configuration instance"""
    global _global_config
    if _global_config is None:
        _global_config = GlobalAgentConfig()
    return _global_config 