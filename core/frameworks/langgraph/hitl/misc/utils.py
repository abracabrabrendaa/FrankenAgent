#!/usr/bin/env python3
"""
HITL Utilities - Centralized configuration and feature flags
"""

from __future__ import annotations
import os
from pathlib import Path
from functools import lru_cache
from typing import Optional, Any, Callable
from importlib import import_module

# Module-level constant to prevent typos
_TRUE = "true"

@lru_cache
def native_hitl_enabled() -> bool:
    """Check if native HITL functionality is enabled"""
    return os.getenv("ENABLE_NATIVE_HITL", "false").lower() == _TRUE

@lru_cache
def get_checkpoint_store() -> Optional[Any]:  # Returns FileCheckpointStore if langgraph available
    """Get checkpoint store instance if enabled, None otherwise
    
    Returns:
        FileCheckpointStore instance if ENABLE_HITL_CKPT=true and langgraph available
        None if checkpointing disabled or langgraph not available
    """
    if os.getenv("ENABLE_HITL_CKPT", "false").lower() != _TRUE:
        return None
    
    try:
        module = import_module("langgraph.persistence")
        FileCheckpointStore = getattr(module, "FileCheckpointStore")
        ckpt_dir = Path(os.getenv("HITL_CKPT_DIR", "~/.cache/hitl_ckpts")) \
                       .expanduser() \
                       .resolve()
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        return FileCheckpointStore(str(ckpt_dir))
    except (ImportError, AttributeError):
        # LangGraph not available
        return None

@lru_cache
def force_hitl_interrupt() -> bool:
    """Check if HITL interrupt should be forced (for testing)"""
    return os.getenv("FORCE_HITL_INTERRUPT", "false").lower() == _TRUE

@lru_cache
def get_langgraph_interrupt() -> Optional[Callable]:
    """Get LangGraph interrupt function if available
    
    Returns:
        LangGraph interrupt function if langgraph available
        None if langgraph not available or interrupt function missing
    """
    try:
        # FIXED: Use correct import path
        from langgraph.types import interrupt
        return interrupt
    except (ImportError, AttributeError):
        return None

# Future extensibility: support multiple interrupt APIs
@lru_cache
def get_interrupt_fn() -> Optional[Callable]:
    """Get interrupt function for current engine (currently LangGraph only)
    
    Returns:
        Interrupt function for current engine if available
        None if no interrupt API available
    """
    return get_langgraph_interrupt() 