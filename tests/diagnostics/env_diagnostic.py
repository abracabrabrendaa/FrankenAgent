#!/usr/bin/env python3
"""
Environment Variable Diagnostic Script for Logging System

This script checks what environment variables are set and verifies they're being
read properly by the logging configuration system.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the project root to the path so we can import core modules
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def check_environment_variables():
    """Check all environment variables related to logging"""
    print("🔍 ENVIRONMENT VARIABLE DIAGNOSTIC")
    print("=" * 50)
    
    # Core logging environment variables
    core_vars = {
        "LOG_LEVEL": "Default log level (DEBUG, INFO, WARNING, ERROR)",
        "LOG_SCHEMA_VALIDATION": "Enable/disable schema validation (true/false)",
        "LOG_CONSOLE": "Enable console output (true/false)",
        "LOG_FILE": "Enable JSONL file output (true/false)",
        "LOG_FILE_PATH": "Path for JSONL log file",
    }
    
    # Advanced feature environment variables
    advanced_vars = {
        "ENABLE_OTEL": "Enable OpenTelemetry integration (true/false)",
        "ENABLE_ENHANCED_OTEL": "Enable enhanced OpenTelemetry (true/false)",
        "OTEL_ENDPOINT": "OpenTelemetry endpoint URL",
        "OTEL_SERVICE_NAME": "OpenTelemetry service name",
        "ENABLE_METRICS": "Enable Prometheus metrics (true/false)",
        "ENABLE_GUARDRAILS": "Enable safety checks (true/false)",
        "GUARDRAILS_RAIL_PATH": "Path to guardrails rail file",
        "GUARDRAILS_MODE": "Guardrails mode (fix, filter, etc.)",
        "CONTEXT_INJECTION_DEBUG": "Enable context injection debugging (true/false)",
    }
    
    # Legacy support variables
    legacy_vars = {
        "LEGACY_LOGGING": "Enable legacy logging system (0/1)",
    }
    
    print("\n📋 CORE LOGGING VARIABLES:")
    print("-" * 30)
    for var, description in core_vars.items():
        value = os.environ.get(var, "NOT SET")
        print(f"  {var:<25} = {value:<15} # {description}")
    
    print("\n🚀 ADVANCED FEATURE VARIABLES:")
    print("-" * 30)
    for var, description in advanced_vars.items():
        value = os.environ.get(var, "NOT SET")
        print(f"  {var:<25} = {value:<15} # {description}")
    
    print("\n🔄 LEGACY SUPPORT VARIABLES:")
    print("-" * 30)
    for var, description in legacy_vars.items():
        value = os.environ.get(var, "NOT SET")
        print(f"  {var:<25} = {value:<15} # {description}")
    
    return core_vars, advanced_vars, legacy_vars

def check_logging_configuration():
    """Check how the logging system reads these environment variables"""
    print("\n🔧 LOGGING CONFIGURATION VERIFICATION")
    print("=" * 50)
    
    try:
        from core.tools.logging.config import UnifiedLoggingConfig
        
        print("✅ Successfully imported UnifiedLoggingConfig")
        
        # Create config from environment
        config = UnifiedLoggingConfig.from_env()
        print("✅ Successfully created config from environment")
        
        # Display the actual configuration
        print("\n📊 ACTUAL CONFIGURATION VALUES:")
        print("-" * 30)
        print(f"  Log Level:           {config.log_level}")
        print(f"  Schema Validation:   {config.enable_schema_validation}")
        
        print("\n  Sinks Configuration:")
        for sink_name, sink_config in config.sinks.items():
            status = "✅ ENABLED" if sink_config.enabled else "❌ DISABLED"
            print(f"    {sink_name:<20} {status}")
            if sink_config.config:
                for key, value in sink_config.config.items():
                    print(f"      {key}: {value}")
        
        print("\n  Listeners Configuration:")
        for listener_name, listener_config in config.listeners.items():
            status = "✅ ENABLED" if listener_config.enabled else "❌ DISABLED"
            print(f"    {listener_name:<20} {status}")
            if listener_config.config:
                for key, value in listener_config.config.items():
                    print(f"      {key}: {value}")
        
        return config
        
    except ImportError as e:
        print(f"❌ Failed to import UnifiedLoggingConfig: {e}")
        return None
    except Exception as e:
        print(f"❌ Failed to create config: {e}")
        return None

def check_logger_initialization():
    """Check if the logger can be initialized"""
    print("\n🚀 LOGGER INITIALIZATION TEST")
    print("=" * 50)
    
    try:
        from core.tools.logging.core.manager import get_logger
        
        print("✅ Successfully imported get_logger")
        
        # Try to get the logger
        logger = get_logger()
        print("✅ Successfully got logger instance")
        
        # Check logger attributes
        print(f"  Logger class: {logger.__class__.__name__}")
        
        if hasattr(logger, 'sink_manager'):
            print(f"  Sink manager: {logger.sink_manager.__class__.__name__}")
            if hasattr(logger.sink_manager, 'sinks'):
                print(f"  Active sinks: {len(logger.sink_manager.sinks)}")
        else:
            print("  No sink manager found")
        
        return logger
        
    except ImportError as e:
        print(f"❌ Failed to import get_logger: {e}")
        return None
    except Exception as e:
        print(f"❌ Failed to get logger: {e}")
        return None

def test_logging_functionality(logger):
    """Test basic logging functionality"""
    if not logger:
        return
    
    print("\n🧪 LOGGING FUNCTIONALITY TEST")
    print("=" * 50)
    
    try:
        # Test different log levels
        logger.info("Test info message", extra={"test": True, "level": "info"})
        logger.warning("Test warning message", extra={"test": True, "level": "warning"})
        logger.error("Test error message", extra={"test": True, "level": "error"})
        
        # Test debug if enabled
        if os.environ.get("LOG_LEVEL", "DEBUG") == "DEBUG":
            logger.debug("Test debug message", extra={"test": True, "level": "debug"})
            print("✅ Debug logging enabled and working")
        else:
            print("ℹ️  Debug logging disabled (LOG_LEVEL != DEBUG)")
        
        print("✅ Basic logging functionality working")
        
    except Exception as e:
        print(f"❌ Logging test failed: {e}")

def check_file_paths():
    """Check if log file paths are accessible"""
    print("\n📁 LOG FILE PATH VERIFICATION")
    print("=" * 50)
    
    # Check default log file path
    default_path = os.environ.get("LOG_FILE_PATH", "data/logs/all_events.jsonl")
    path = Path(default_path)
    
    print(f"  Default log path: {default_path}")
    print(f"  Path exists: {'✅ YES' if path.exists() else '❌ NO'}")
    print(f"  Path is file: {'✅ YES' if path.is_file() else '❌ NO'}")
    print(f"  Path is writable: {'✅ YES' if path.parent.exists() and os.access(path.parent, os.W_OK) else '❌ NO'}")
    
    # Check if directory exists
    if not path.parent.exists():
        print(f"  ⚠️  Directory {path.parent} does not exist")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            print(f"  ✅ Created directory {path.parent}")
        except Exception as e:
            print(f"  ❌ Failed to create directory: {e}")
    
    # Check guardrails path
    guardrails_path = os.environ.get("GUARDRAILS_RAIL_PATH", "config/guardrails/default.rail")
    guardrails_file = Path(guardrails_path)
    print(f"\n  Guardrails path: {guardrails_path}")
    print(f"  Guardrails exists: {'✅ YES' if guardrails_file.exists() else '❌ NO'}")

def main():
    """Run the complete diagnostic"""
    print("🚀 LOGGING SYSTEM ENVIRONMENT DIAGNOSTIC")
    print("=" * 60)
    print(f"Python version: {sys.version}")
    print(f"Working directory: {os.getcwd()}")
    print(f"Project root: {project_root}")
    
    # Check environment variables
    core_vars, advanced_vars, legacy_vars = check_environment_variables()
    
    # Check logging configuration
    config = check_logging_configuration()
    
    # Check logger initialization
    logger = check_logger_initialization()
    
    # Test logging functionality
    test_logging_functionality(logger)
    
    # Check file paths
    check_file_paths()
    
    # Summary
    print("\n📋 DIAGNOSTIC SUMMARY")
    print("=" * 50)
    
    total_vars = len(core_vars) + len(advanced_vars) + len(legacy_vars)
    set_vars = sum(1 for var in list(core_vars.keys()) + list(advanced_vars.keys()) + list(legacy_vars.keys()) 
                  if os.environ.get(var) is not None)
    
    print(f"  Total environment variables checked: {total_vars}")
    print(f"  Variables explicitly set: {set_vars}")
    print(f"  Variables using defaults: {total_vars - set_vars}")
    print(f"  Configuration loaded: {'✅ YES' if config else '❌ NO'}")
    print(f"  Logger initialized: {'✅ YES' if logger else '❌ NO'}")
    
    if config and logger:
        print("\n🎉 All systems operational! Your logging configuration is working correctly.")
    else:
        print("\n⚠️  Some issues detected. Check the error messages above.")
    
    print("\n💡 RECOMMENDATIONS:")
    print("  - Set LOG_LEVEL=DEBUG for development")
    print("  - Set LOG_CONSOLE=true to see logs in console")
    print("  - Set LOG_FILE=true to save logs to file")
    print("  - Set ENABLE_OTEL=true if using OpenTelemetry")

if __name__ == "__main__":
    main()
