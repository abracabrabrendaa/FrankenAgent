#!/usr/bin/env python3
"""
Display Configuration System
Provides environment-based display mode control and configuration management
"""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

class DisplayMode(Enum):
    """Supported display modes"""
    SILENT = "silent"           # No output
    MINIMAL = "minimal"         # Just status updates
    DETAILED = "detailed"       # Full information
    JSON = "json"              # JSON output
    DEBUG = "debug"            # Debug mode with extra information

@dataclass
class DisplayConfig:
    """Configuration for display system behavior"""
    mode: DisplayMode = DisplayMode.DETAILED
    show_debug: bool = False
    show_metadata: bool = True
    show_timing: bool = True
    show_progress: bool = True
    separator_style: str = "="
    separator_length: int = 60
    force_flush: bool = True

class DisplayConfigManager:
    """Manages display configuration with environment variable support"""
    
    def __init__(self):
        self._config = self._load_from_environment()
    
    def _load_from_environment(self) -> DisplayConfig:
        """Load configuration from environment variables"""
        # Display mode
        mode_str = os.getenv("DISPLAY_MODE", "detailed").lower()
        try:
            mode = DisplayMode(mode_str)
        except ValueError:
            mode = DisplayMode.DETAILED
        
        # Debug mode - unified with LOG_LEVEL
        show_debug = os.getenv("LOG_LEVEL", "DEBUG").upper() == "DEBUG"
        
        # Metadata display
        show_metadata = os.getenv("DISPLAY_SHOW_METADATA", "true").lower() == "true"
        
        # Timing display
        show_timing = os.getenv("DISPLAY_SHOW_TIMING", "true").lower() == "true"
        
        # Progress display
        show_progress = os.getenv("DISPLAY_SHOW_PROGRESS", "true").lower() == "true"
        
        # Separator settings
        separator_style = os.getenv("DISPLAY_SEPARATOR_STYLE", "=")
        separator_length = int(os.getenv("DISPLAY_SEPARATOR_LENGTH", "60"))
        
        # Force flush
        force_flush = os.getenv("DISPLAY_FORCE_FLUSH", "true").lower() == "true"

        return DisplayConfig(
            mode=mode,
            show_debug=show_debug,
            show_metadata=show_metadata,
            show_timing=show_timing,
            show_progress=show_progress,
            separator_style=separator_style,
            separator_length=separator_length,
            force_flush=force_flush
        )
    
    def get_config(self) -> DisplayConfig:
        """Get current display configuration"""
        # Check if any relevant environment variables have changed and reload if needed
        current_log_level = os.getenv("LOG_LEVEL", "DEBUG").upper()
        current_show_debug = current_log_level == "DEBUG"
        current_mode = os.getenv("DISPLAY_MODE", "detailed").lower()
        current_show_metadata = os.getenv("DISPLAY_SHOW_METADATA", "true").lower() == "true"
        current_show_timing = os.getenv("DISPLAY_SHOW_TIMING", "true").lower() == "true"
        current_show_progress = os.getenv("DISPLAY_SHOW_PROGRESS", "true").lower() == "true"
        
        # If any setting has changed, reload configuration
        if (self._config.show_debug != current_show_debug or
            self._config.mode.value != current_mode or
            self._config.show_metadata != current_show_metadata or
            self._config.show_timing != current_show_timing or
            self._config.show_progress != current_show_progress):
            self.reload_from_environment()
        
        return self._config
    
    def update_config(self, **kwargs) -> None:
        """Update configuration with new values"""
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
    
    def set_mode(self, mode: DisplayMode) -> None:
        """Set display mode"""
        self._config.mode = mode
    
    def enable_debug(self, enabled: bool = True) -> None:
        """Enable or disable debug mode"""
        self._config.show_debug = enabled
    
    def is_debug_enabled(self) -> bool:
        """Check if debug mode is enabled"""
        return self._config.show_debug
    
    def is_silent_mode(self) -> bool:
        """Check if silent mode is enabled"""
        return self._config.mode == DisplayMode.SILENT
    
    def is_json_mode(self) -> bool:
        """Check if JSON mode is enabled"""
        return self._config.mode == DisplayMode.JSON
    
    def is_minimal_mode(self) -> bool:
        """Check if minimal mode is enabled"""
        return self._config.mode == DisplayMode.MINIMAL
    
    def is_detailed_mode(self) -> bool:
        """Check if detailed mode is enabled"""
        return self._config.mode == DisplayMode.DETAILED
    
    def reload_from_environment(self) -> None:
        """Reload configuration from environment variables"""
        self._config = self._load_from_environment()

    def get_environment_state(self) -> Dict[str, str]:
        """Get current environment variable state for debugging"""
        return {
            "DISPLAY_MODE": os.getenv("DISPLAY_MODE", "detailed"),
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "DEBUG"),
            "DISPLAY_SHOW_METADATA": os.getenv("DISPLAY_SHOW_METADATA", "true"),
            "DISPLAY_SHOW_TIMING": os.getenv("DISPLAY_SHOW_TIMING", "true"),
            "DISPLAY_SHOW_PROGRESS": os.getenv("DISPLAY_SHOW_PROGRESS", "true"),
            "DISPLAY_FORCE_FLUSH": os.getenv("DISPLAY_FORCE_FLUSH", "true"),
        }

# Global configuration manager instance
_config_manager = DisplayConfigManager()

def get_display_config() -> DisplayConfig:
    """Get the current display configuration"""
    return _config_manager.get_config()

def get_display_config_manager() -> DisplayConfigManager:
    """Get the display configuration manager"""
    return _config_manager

def get_display_environment_state() -> Dict[str, str]:
    """Get current display environment variable state for debugging"""
    return _config_manager.get_environment_state()

def set_display_mode(mode: DisplayMode) -> None:
    """Set the display mode"""
    _config_manager.set_mode(mode)

def enable_debug_mode(enabled: bool = True) -> None:
    """Enable or disable debug mode by updating config directly"""
    # Don't mutate environment - update config directly
    _config_manager.enable_debug(enabled)

def is_debug_enabled() -> bool:
    """Check if debug mode is enabled"""
    return _config_manager.is_debug_enabled()

def is_silent_mode() -> bool:
    """Check if silent mode is enabled"""
    return _config_manager.is_silent_mode()

def reload_config() -> None:
    """Reload configuration from environment variables"""
    _config_manager.reload_from_environment()

# Convenience functions for common operations
def set_silent_mode() -> None:
    """Set display to silent mode"""
    set_display_mode(DisplayMode.SILENT)

def set_minimal_mode() -> None:
    """Set display to minimal mode"""
    set_display_mode(DisplayMode.MINIMAL)

def set_detailed_mode() -> None:
    """Set display to detailed mode"""
    set_display_mode(DisplayMode.DETAILED)

def set_json_mode() -> None:
    """Set display to JSON mode"""
    set_display_mode(DisplayMode.JSON)

def set_debug_mode() -> None:
    """Set display to debug mode"""
    set_display_mode(DisplayMode.DEBUG)
    enable_debug_mode(True) 