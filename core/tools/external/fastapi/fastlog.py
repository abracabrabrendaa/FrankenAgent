#!/usr/bin/env python3
"""
FastAPI Logging Wrapper
Provides file-only logging for FastAPI operations with structured logging support
"""

from typing import Dict, Any, Optional
from datetime import datetime
from core.tools.logging.core.manager import get_logger


# Disable console output for FastAPI logs - only critical errors to console
logger = get_logger()

class FastAPILogger:
    """FastAPI-specific logger that writes to file only with structured logging support"""
    
    def __init__(self, log_file: str = "fastapi_tool_logs.jsonl"):
        self.log_file = log_file
    
    def log_request(self, method: str, path: str, client_ip: str, 
                   status_code: int, duration_ms: float, key: Optional[str] = None,
                   payload_size: Optional[int] = None, **kwargs):
        """Log HTTP request details"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "api_request",
            "method": method,
            "path": path,
            "client_ip": client_ip,
            "status_code": status_code,
            "duration_ms": round(duration_ms, 3),
            "key": key,
            "payload_size": payload_size,
            **kwargs
        }
        
        # Write structured log
        logger.emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write human-readable log
        key_info = f" key={key}" if key else ""
        size_info = f" size={payload_size}" if payload_size else ""
        logger.info(f"{method} {path} from {client_ip} → {status_code} ({duration_ms:.3f}s){key_info}{size_info}")
    
    def log_error(self, method: str, path: str, error: Exception, 
                 client_ip: Optional[str] = None, key: Optional[str] = None, **kwargs):
        """Log error details with context"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "api_error",
            "method": method,
            "path": path,
            "client_ip": client_ip,
            "key": key,
            "error_type": type(error).__name__,
            "error_message": str(error),
            **kwargs
        }
        
        # Write structured log
        logger.emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write detailed error log with stack trace
        logger.exception(f"Error on {method} {path} from {client_ip or 'unknown'}: {error}")
    
    def log_tool_execution(self, tool_name: str, status: str, input_key: Optional[str] = None,
                          output_key: Optional[str] = None, retry_count: Optional[int] = None,
                          duration_ms: Optional[float] = None, error: Optional[str] = None,
                          save_key: Optional[str] = None, **kwargs):
        """Log tool execution details from plugin"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "tool_execution",
            "tool": tool_name,
            "status": status,
            "input_key": input_key,
            "output_key": output_key,
            "retry_count": retry_count,
            "duration_ms": round(duration_ms, 3) if duration_ms else None,
            "error": error,
            "save_key": save_key,
            **kwargs
        }
        
        # Write structured log
        logger.emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write human-readable log
        retry_info = f" (retry: {retry_count})" if retry_count else ""
        save_info = f" (saved: {save_key})" if save_key else ""
        duration_info = f" ({duration_ms:.3f}ms)" if duration_ms else ""
        logger.info(f"Tool {tool_name} → {status}{retry_info}{save_info}{duration_info}")
    
    def log_structured(self, log_data: Dict[str, Any]):
        """Log arbitrary structured data (for /logs endpoint)"""
        # Ensure timestamp is present
        if "timestamp" not in log_data:
            log_data["timestamp"] = datetime.utcnow().isoformat()
        
        # Add event type if not present
        if "event_type" not in log_data:
            log_data["event_type"] = "structured_log"
        
        # Write structured log
        emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write summary to main log
        event_type = log_data.get("event_type", "unknown")
        tool = log_data.get("tool", "unknown")
        status = log_data.get("status", "unknown")
        logger.info(f"Structured log [{event_type}]: {tool} → {status}")
    
    def log_server_lifecycle(self, action: str, host: str, port: int, 
                           config: Optional[Dict[str, Any]] = None, **kwargs):
        """Log server start/stop events"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "server_lifecycle",
            "action": action,
            "host": host,
            "port": port,
            "config": config,
            **kwargs
        }
        
        # Write structured log
        emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write human-readable log
        config_info = f" (auth: {config.get('auth', {}).get('enabled', False)})" if config else ""
        logger.info(f"FastAPI server {action} on {host}:{port}{config_info}")
    
    def log_rate_limit(self, client_ip: str, endpoint: str, limit_exceeded: bool, 
                      current_count: Optional[int] = None, limit: Optional[int] = None, **kwargs):
        """Log rate limiting events"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "rate_limit",
            "client_ip": client_ip,
            "endpoint": endpoint,
            "limit_exceeded": limit_exceeded,
            "current_count": current_count,
            "limit": limit,
            **kwargs
        }
        
        # Write structured log
        emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write human-readable log
        if limit_exceeded:
            logger.warning(f"Rate limit exceeded for {client_ip} on {endpoint} ({current_count}/{limit})")
        else:
            logger.debug(f"Rate limit check for {client_ip} on {endpoint} ({current_count}/{limit})")
    
    def log_auth_event(self, client_ip: str, endpoint: str, success: bool, 
                      token_provided: bool, **kwargs):
        """Log authentication events"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "auth_event",
            "client_ip": client_ip,
            "endpoint": endpoint,
            "success": success,
            "token_provided": token_provided,
            **kwargs
        }
        
        # Write structured log
        emit(log_data.get("event_type", "log_event"), **log_data)
        
        # Write human-readable log
        if not success:
            logger.warning(f"Auth failed for {client_ip} on {endpoint} (token: {token_provided})")
        else:
            logger.debug(f"Auth success for {client_ip} on {endpoint}")

# Export singleton instance
fastapi_logger = FastAPILogger()

# Convenience functions for direct use
def log_request(*args, **kwargs):
    """Convenience function for logging requests"""
    fastapi_logger.log_request(*args, **kwargs)

def log_error(*args, **kwargs):
    """Convenience function for logging errors"""
    fastapi_logger.log_error(*args, **kwargs)

def log_tool_execution(*args, **kwargs):
    """Convenience function for logging tool execution"""
    fastapi_logger.log_tool_execution(*args, **kwargs)

def log_structured(*args, **kwargs):
    """Convenience function for logging structured data"""
    fastapi_logger.log_structured(*args, **kwargs) 