# Core Engine Registry Package
# Provides dynamic engine loading and validation based on YAML configurations

from typing import Dict, Any, List, Optional, Callable
from pathlib import Path
import yaml
from dataclasses import dataclass, field
from core.tools.logging.core.manager import get_logger

@dataclass
class EngineRule:
    """Individual validation rule for an engine"""
    rule: str
    description: str
    severity: str  # error, warning, info
    validator: Optional[Callable] = None

@dataclass
class PortConfig:
    """Port configuration for an engine"""
    type: str
    class_name: str  # Changed from 'class' to avoid Python keyword conflict
    config: Dict[str, Any] = field(default_factory=dict)

@dataclass
class EngineConfig:
    """Complete engine configuration"""
    name: str
    description: str
    version: str
    required_ids: Optional[List[Dict[str, Any]]] = None  # Now optional, managed by ID Manager
    field_rules: Optional[Dict[str, Any]] = None
    validation: Optional[List[Dict[str, Any]]] = None  # Keep as dict for now
    execution: Optional[Dict[str, Any]] = None
    port: Optional[PortConfig] = None  # NEW: Port configuration

class EngineRegistry:
    """Dynamic engine registry loaded from YAML files - Singleton pattern"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls, config_dir: str = "config/engines"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config_dir: str = "config/engines"):
        # Only initialize once
        if not self._initialized:
            self.config_dir = Path(config_dir)
            self.engines: Dict[str, EngineConfig] = {}
            self.logger = get_logger()
            self._load_engines()
            self._initialized = True
    
    def _load_engines(self):
        """Load all engine configurations from YAML files"""
        if not self.config_dir.exists():
            self.logger.warning(f"Engine config directory {self.config_dir} does not exist")
            return
            
        for yaml_file in self.config_dir.glob("*.yaml"):
            engine_name = yaml_file.stem
            try:
                with open(yaml_file, 'r') as f:
                    data = yaml.safe_load(f)
                    
                # Convert nested port configuration to PortConfig object
                if 'port' in data and isinstance(data['port'], dict):
                    data['port'] = PortConfig(**data['port'])
                    
                self.engines[engine_name] = EngineConfig(**data)
                self.logger.info(f"Loaded engine: {engine_name}")
            except Exception as e:
                self.logger.error(f"Error loading engine {engine_name}: {e}")
    
    def get_engine(self, name: str) -> EngineConfig:
        """Get engine configuration by name"""
        if name not in self.engines:
            available = ", ".join(self.engines.keys())
            raise ValueError(f"Unknown engine: {name}. Available engines: {available}")
        return self.engines[name]
    
    def list_engines(self) -> List[str]:
        """List all available engine names"""
        return list(self.engines.keys())
    
    def validate_workflow(self, engine_name: str, config_data: Dict[str, Any]) -> List[str]:
        """Validate workflow against engine rules"""
        engine = self.get_engine(engine_name)
        errors = []
        
        # Check if field_rules exist
        if not engine.field_rules:
            return errors
        
        # Validate required fields
        for field_rule in engine.field_rules.get("required_fields", []):
            field_name = field_rule["field"]
            if field_name not in config_data:
                errors.append(f"Required field '{field_name}': {field_rule['description']}")
            elif field_rule.get("min_length") and len(config_data[field_name]) < field_rule["min_length"]:
                errors.append(f"Field '{field_name}' must have at least {field_rule['min_length']} items")
            elif field_rule.get("min_keys") and len(config_data[field_name]) < field_rule["min_keys"]:
                errors.append(f"Field '{field_name}' must have at least {field_rule['min_keys']} keys")
        
        # Validate forbidden fields
        for field_rule in engine.field_rules.get("forbidden_fields", []):
            field_name = field_rule["field"]
            if field_name in config_data and config_data[field_name] is not None:
                errors.append(f"Forbidden field '{field_name}': {field_rule['reason']}")
        
        # Validate field types and values
        for field_rule in engine.field_rules.get("required_fields", []):
            field_name = field_rule["field"]
            if field_name in config_data:
                value = config_data[field_name]
                expected_type = field_rule.get("type")
                if expected_type == "list" and not isinstance(value, list):
                    errors.append(f"Field '{field_name}' must be a list")
                elif expected_type == "dict" and not isinstance(value, dict):
                    errors.append(f"Field '{field_name}' must be a dict")
                elif expected_type == "string" and not isinstance(value, str):
                    errors.append(f"Field '{field_name}' must be a string")
                elif expected_type == "integer" and not isinstance(value, int):
                    errors.append(f"Field '{field_name}' must be an integer")
                
                # Validate allowed values for enums
                if "allowed_values" in field_rule and value not in field_rule["allowed_values"]:
                    allowed = ", ".join(field_rule["allowed_values"])
                    errors.append(f"Field '{field_name}' must be one of: {allowed}")
        
        # Run custom validation rules (skip for now since we don't have custom validators)
        # for rule in engine.validation:
        #     if rule.validator:
        #         try:
        #             rule.validator(config_data)
        #         except Exception as e:
        #             errors.append(f"Validation rule '{rule.rule}' failed: {e}")
        
        return errors
    
    # ID generation moved to ID Manager
    # This method is deprecated - use ID Manager instead
    
    def get_engine_info(self, name: str) -> Dict[str, Any]:
        """Get comprehensive engine information"""
        engine = self.get_engine(name)
        return {
            "name": engine.name,
            "description": engine.description,
            "version": engine.version,
            "supports_streaming": engine.execution.get("supports_streaming", False) if engine.execution else False,
            "supports_hitl": engine.execution.get("supports_hitl", False) if engine.execution else False,
            "supports_resume": engine.execution.get("supports_resume", False) if engine.execution else False,
            "checkpoint_strategy": engine.execution.get("checkpoint_strategy", "none") if engine.execution else "none",
            "plugin_naming": engine.execution.get("plugin_naming", "plugins") if engine.execution else "plugins",
            "required_fields": [f["field"] for f in engine.field_rules.get("required_fields", [])] if engine.field_rules else [],
            "forbidden_fields": [f["field"] for f in engine.field_rules.get("forbidden_fields", [])] if engine.field_rules else []
        }
