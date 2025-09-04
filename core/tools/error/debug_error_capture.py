"""
Enhanced debug error capture system for comprehensive error visibility in debug mode.

This module provides comprehensive error context capture that integrates with the 
existing display_v2 and logging systems to show full error details when debug mode
is enabled via LOG_LEVEL=DEBUG.
"""

import os
import sys
import traceback
from datetime import datetime
from typing import Any, Dict, Optional, List


# Use the correct import path for the unified logging system
from core.tools.logging.core.manager import get_logger

logger = get_logger()

class DebugErrorCapture:
    """Enhanced error capture for debug mode with full context preservation"""
    
    def __init__(self):
        self.errors: List[Dict[str, Any]] = []
        self.enabled = os.getenv("LOG_LEVEL") == "DEBUG"
        self._original_excepthook = None
    
    def capture_error(self,
                     error: Exception,
                     context: Optional[Dict[str, Any]] = None,
                     agent_name: Optional[str] = None,
                     node_name: Optional[str] = None,
                     operation: Optional[str] = None,
                     workflow_name: Optional[str] = None) -> Dict[str, Any]:
        """Capture comprehensive error information for debug mode"""
        
        if not self.enabled:
            # In non-debug mode, still capture but don't return error dict
            # This allows the error to bubble up naturally
            return {}
        
        error_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "error_type": type(error).__name__,
            "error_message": str(error),
            "stack_trace": traceback.format_exc(),
            "agent_name": agent_name,
            "node_name": node_name,
            "operation": operation,
            "workflow_name": workflow_name,
            "context": context or {},
            "system_info": {
                "python_version": sys.version,
                "platform": sys.platform,
                "cwd": os.getcwd(),
                "pid": os.getpid()
            }
        }
        
        # Add locals from exception frame for deeper debugging
        try:
            tb = sys.exc_info()[2]
            if tb:
                frame = tb.tb_frame
                error_record["local_variables"] = {
                    k: str(v)[:1000]  # Truncate long values
                    for k, v in frame.f_locals.items()
                    if not k.startswith('_') and k not in ['self', 'cls']
                }
        except Exception as capture_error:
            error_record["local_variables"] = f"Failed to capture: {capture_error}"
        
        self.errors.append(error_record)
        
        # Emit structured error event via unified logging
        try:
            logger.emit("debug_error", **error_record)
        except Exception as emit_error:
            # Fallback to basic error logging if the unified logger fails
            logger.emit("error", message="Failed to emit debug_error event", extra=error_record)
        
        return error_record
    
    def capture_agent_error(self,
                          agent_name: str,
                          error: Exception,
                          task: Optional[str] = None,
                          inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Specialized agent error capture"""
        context = {
            "task": task,
            "inputs": self._safe_serialize(inputs),
            "agent_type": agent_name
        }
        return self.capture_error(
            error, 
            context=context, 
            agent_name=agent_name,
            operation="agent_execution"
        )
    
    def capture_node_error(self,
                          node_name: str,
                          error: Exception,
                          node_config: Optional[Dict[str, Any]] = None,
                          state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Specialized node error capture"""
        context = {
            "node_config": self._safe_serialize(node_config),
            "available_state_keys": list(state.keys()) if state else [],
            "state_preview": {k: str(v)[:200] for k, v in (state or {}).items()}
        }
        return self.capture_error(
            error, 
            context=context, 
            node_name=node_name,
            operation="node_execution"
        )
    
    def get_errors(self, agent_name: Optional[str] = None, node_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve captured errors, optionally filtered"""
        errors = self.errors
        
        if agent_name:
            errors = [e for e in errors if e.get('agent_name') == agent_name]
        if node_name:
            errors = [e for e in errors if e.get('node_name') == node_name]
            
        return errors
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of captured errors"""
        if not self.errors:
            return {"total_errors": 0, "by_type": {}, "by_agent": {}, "by_node": {}}
        
        summary = {
            "total_errors": len(self.errors),
            "by_type": {},
            "by_agent": {},
            "by_node": {},
            "by_operation": {}
        }
        
        for error in self.errors:
            error_type = error['error_type']
            agent = error.get('agent_name', 'unknown')
            node = error.get('node_name', 'unknown')
            operation = error.get('operation', 'unknown')
            
            summary['by_type'][error_type] = summary['by_type'].get(error_type, 0) + 1
            summary['by_agent'][agent] = summary['by_agent'].get(agent, 0) + 1
            summary['by_node'][node] = summary['by_node'].get(node, 0) + 1
            summary['by_operation'][operation] = summary['by_operation'].get(operation, 0) + 1
            
        return summary
    
    def clear_errors(self):
        """Clear captured errors"""
        self.errors.clear()
    
    def _safe_serialize(self, obj: Any) -> Any:
        """Safely serialize objects for JSON storage"""
        try:
            if obj is None:
                return None
            if isinstance(obj, (str, int, float, bool)):
                return obj
            if isinstance(obj, dict):
                return {k: self._safe_serialize(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [self._safe_serialize(item) for item in obj]
            return str(obj)[:1000]
        except Exception as e:
            return f"<serialization_error: {e}>"

# Global instance
debug_capture = DebugErrorCapture()

# Convenience functions
def capture_agent_error(agent_name: str, error: Exception, **kwargs):
    """Convenience function for agent error capture"""
    return debug_capture.capture_agent_error(agent_name, error, **kwargs)

def capture_node_error(node_name: str, error: Exception, **kwargs):
    """Convenience function for node error capture"""
    return debug_capture.capture_node_error(node_name, error, **kwargs)

def get_debug_errors(**kwargs):
    """Convenience function to get debug errors"""
    return debug_capture.get_errors(**kwargs)

def print_debug_summary():
    """Print debug error summary to console"""
    if not debug_capture.enabled:
        print("Debug error capture is disabled (set LOG_LEVEL=DEBUG to enable)")
        return
        
    summary = debug_capture.get_error_summary()
    if summary['total_errors'] == 0:
        print("No errors captured in debug mode")
        return
        
    print("\n🔍 Debug Error Summary")
    print("=" * 50)
    print(f"Total Errors: {summary['total_errors']}")
    
    if summary['by_type']:
        print("\nBy Error Type:")
        for error_type, count in summary['by_type'].items():
            print(f"  • {error_type}: {count}")
    
    if summary['by_agent']:
        print("\nBy Agent:")
        for agent, count in summary['by_agent'].items():
            print(f"  • {agent}: {count}")
            
    if summary['by_node']:
        print("\nBy Node:")
        for node, count in summary['by_node'].items():
            print(f"  • {node}: {count}")