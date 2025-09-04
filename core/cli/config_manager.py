"""
Simple configuration discovery for CLI applications
"""

import json
from pathlib import Path
from typing import Dict, Any


def discover_workflow_configs(config_dir: Path) -> Dict[str, Dict[str, Any]]:
    """
    Discover and load workflow configurations with subdirectory support.
    
    Args:
        config_dir: Directory to search for workflow configs
        
    Returns:
        Dictionary mapping workflow names to their config data and paths
    """
    configs = {}
    
    if not config_dir.exists():
        print(f"❌ Workflow config directory not found: {config_dir}")
        return configs
    
    # Use rglob to search recursively through subdirectories
    for path in sorted(config_dir.rglob("*.json")):
        try:
            with path.open('r', encoding='utf-8') as f:
                cfg = json.load(f)
            
            # Use just the filename (without extension) as the workflow name
            workflow_name = path.stem
            
            # Store the full path for reference
            configs[workflow_name] = {
                'config': cfg,
                'path': path
            }
        except Exception as e:
            print(f"⚠️ Error loading {path}: {e}")
            continue
    
    return configs


def list_workflows_by_engine(configs: Dict[str, Dict[str, Any]], config_dir: Path) -> Dict[str, list]:
    """
    List workflows grouped by engine type.
    
    Args:
        configs: Dictionary of workflow configurations
        config_dir: Base configuration directory
        
    Returns:
        Dictionary mapping engine names to lists of workflow info
    """
    engines = {}
    
    for name, data in configs.items():
        cfg = data['config']
        path = data['path']
        
        # Extract engine from path (first directory)
        try:
            relative_path = path.relative_to(config_dir)
            engine = relative_path.parts[0] if len(relative_path.parts) > 1 else 'root'
        except ValueError:
            # Path is not relative to config_dir, use 'root'
            engine = 'root'
        
        if engine not in engines:
            engines[engine] = []
        engines[engine].append((name, cfg, path))
    
    return engines
