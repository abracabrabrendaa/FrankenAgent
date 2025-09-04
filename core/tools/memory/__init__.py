#!/usr/bin/env python3
"""
Unified Memory Tools Package
Consolidated caching and delta capture utilities
"""

# Caching system exports
from core.tools.memory.caching import (
    # SimpleCache class and global instance
    SimpleCache,
    global_cache,
    
    # Workflow-focused caching functions
    read_from_cache,
    write_to_cache,
    cache_exists,
    clear_expired_cache,
    get_cache_stats,
    generate_cache_key,
    cache_result,
    cache_result_async,
    
    # Decorators
    with_cache,
    with_cache_async,
    cache_result_decorator
)

# Delta capture exports
from core.tools.memory.delta_capture import (
    DeltaType,
    DeltaCapture
)

__all__ = [
    # Caching
    'SimpleCache',
    'global_cache',
    'read_from_cache',
    'write_to_cache', 
    'cache_exists',
    'clear_expired_cache',
    'get_cache_stats',
    'generate_cache_key',
    'cache_result',
    'cache_result_async',
    'with_cache',
    'with_cache_async',
    'cache_result_decorator',
    
    # Delta Capture
    'DeltaType',
    'DeltaCapture'
]
