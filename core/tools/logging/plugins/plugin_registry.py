"""
Logging Plugin Registry for automatic plugin discovery and registration

Provides a centralized registry for discovering and registering logging plugins
via entry points and file system scanning.
"""

import importlib.metadata
import importlib.util
import logging
from pathlib import Path
from typing import  Callable
from core.tools.logging.config.config import UnifiedLoggingConfig

logger = logging.getLogger(__name__)

class LoggingPluginRegistry:
    """Registry for logging plugins with automatic discovery"""
    
    def __init__(self, config: UnifiedLoggingConfig):
        self.config = config
        self.sinks = {}
        self.listeners = {}
        self._discover_plugins()
    
    def _discover_plugins(self):
        """Discover available plugins via entry points and file system"""
        # Discover via entry points
        try:
            entry_points = importlib.metadata.entry_points(group="agno_mvp.logging_plugins")
            for entry_point in entry_points:
                plugin_func = entry_point.load()
                plugin_name = entry_point.name
                plugin_type = self._classify_plugin(plugin_func)
                
                if plugin_type == "sink":
                    self.sinks[plugin_name] = plugin_func
                elif plugin_type == "listener":
                    self.listeners[plugin_name] = plugin_func
        except Exception as e:
            logger.warning(f"Entry point discovery failed: {e}")
        
        # Fallback to file-based discovery
        self._discover_file_plugins()
    
    def _discover_file_plugins(self):
        """Discover plugins from plugins/ directory"""
        plugins_dir = Path(__file__).parent
        
        if not plugins_dir.exists():
            logger.warning(f"Plugins directory does not exist: {plugins_dir}")
            return
        
        logger.info(f"Scanning for plugins in: {plugins_dir}")
        
        # Discover plugins from all subdirectories
        for plugin_file in plugins_dir.rglob("*.py"):
            if plugin_file.name.startswith("_"):
                continue
                
            logger.info(f"Checking plugin file: {plugin_file}")
            
            try:
                # Import plugin module
                spec = importlib.util.spec_from_file_location(
                    plugin_file.stem, plugin_file
                )
                if spec is None or spec.loader is None:
                    logger.warning(f"Failed to create spec for {plugin_file}")
                    continue
                    
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Check for register function
                if hasattr(module, "register"):
                    plugin_name = plugin_file.stem
                    plugin_type = self._classify_plugin_by_path(plugin_file)
                    
                    logger.info(f"Found register function in {plugin_name}, type: {plugin_type}")
                    
                    if plugin_type == "sink":
                        self.sinks[plugin_name] = module.register
                        logger.info(f"Discovered sink plugin: {plugin_name} from {plugin_file}")
                    elif plugin_type == "listener":
                        self.listeners[plugin_name] = module.register
                        logger.info(f"Discovered listener plugin: {plugin_name} from {plugin_file}")
                else:
                    logger.info(f"No register function found in {plugin_file}")
                        
            except Exception as e:
                logger.warning(f"Failed to load plugin {plugin_file}: {e}")
        
        logger.info(f"Plugin discovery complete. Found {len(self.sinks)} sinks, {len(self.listeners)} listeners")
        logger.info(f"Sinks: {list(self.sinks.keys())}")
        logger.info(f"Listeners: {list(self.listeners.keys())}")
    
    def _classify_plugin_by_path(self, plugin_file: Path) -> str:
        """Classify plugin as sink or listener based on file path"""
        # Check if the file is in a sinks or listeners subdirectory
        if "sinks" in str(plugin_file):
            return "sink"
        elif "listeners" in str(plugin_file):
            return "listener"
        else:
            # Fallback: check if the file name contains sink or listener
            filename = plugin_file.name.lower()
            if "sink" in filename:
                return "sink"
            elif "listener" in filename:
                return "listener"
            else:
                # Default to listener for backward compatibility
                return "listener"
    
    def _classify_plugin(self, plugin_func: Callable) -> str:
        """Classify plugin as sink or listener based on function signature"""
        # Could be enhanced with type hints or naming conventions
        return "sink" if "sink" in plugin_func.__name__.lower() else "listener"
    
    def register_enabled_plugins(self, logger):
        """Register all enabled plugins with FAIL-FAST behavior"""
        # Register sinks
        for name, plugin_func in self.sinks.items():
            if self.config.should_load_plugin(name):
                try:
                    # Check if plugin is available
                    if hasattr(plugin_func, "is_available"):
                        if not plugin_func.is_available():
                            raise RuntimeError(f"Plugin {name} is not available")
                    
                    # Register plugin
                    plugin_func(logger, self.config.get_plugin_config(name))
                    logger.app_logger.info(f"Registered sink plugin: {name}")
                    
                except Exception as e:
                    # ❌ FAIL FAST - Don't continue with broken plugins
                    raise RuntimeError(f"Critical plugin registration failed: {name} ({type(e).__name__}: {e})") from e
        
        # Register listeners
        for name, plugin_func in self.listeners.items():
            if self.config.should_load_plugin(name):
                try:
                    # Check if plugin is available
                    if hasattr(plugin_func, "is_available"):
                        if not plugin_func.is_available():
                            raise RuntimeError(f"Plugin {name} is not available")
                    
                    # Register plugin
                    plugin_func(logger, self.config.get_plugin_config(name))
                    logger.app_logger.info(f"Registered listener plugin: {name}")
                    
                except Exception as e:
                    # ❌ FAIL FAST - Don't continue with broken plugins
                    raise RuntimeError(f"Critical plugin registration failed: {name} ({type(e).__name__}: {e})") from e 