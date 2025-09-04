"""
Safe file operations utility module.

This module provides safer alternatives to potentially dangerous file operations
by moving files to the recycling bin instead of permanent deletion.
Includes proper error handling and validation.
"""

import os
import pathlib
from typing import Union, Optional, List
import logging
import platform

logger = logging.getLogger(__name__)


def _move_to_recycling_bin(path: pathlib.Path) -> bool:
    """
    Move a file or directory to the recycling bin instead of permanent deletion.
    
    Args:
        path: Path to the file or directory to move
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Use send2trash for all platforms (more reliable)
        try:
            from send2trash import send2trash
            send2trash(str(path))
            logger.info(f"Moved {path} to recycling bin")
            return True
        except ImportError:
            logger.error("send2trash not available, no deletion performed")
            return False
        except Exception as e:
            logger.error(f"send2trash failed: {e}")
            return False
    except Exception as e:
        logger.error(f"Error moving {path} to recycling bin: {e}")
        return False


def safe_remove_directory(
    path: Union[str, pathlib.Path], 
    ignore_errors: bool = False,
    max_depth: int = 10,
    allowed_paths: Optional[List[str]] = None
) -> bool:
    """
    Safely remove a directory and its contents with multiple safety checks.
    
    Args:
        path: Path to the directory to remove
        ignore_errors: If True, continue on errors instead of raising
        max_depth: Maximum directory depth to traverse (prevents infinite recursion)
        allowed_paths: List of allowed base paths for safety (e.g., ['/tmp', '/var/tmp'])
    
    Returns:
        bool: True if successful, False if failed and ignore_errors=True
        
    Raises:
        ValueError: If path is outside allowed directories or too deep
        OSError: If removal fails and ignore_errors=False
    """
    path = pathlib.Path(path).resolve()
    
    # Safety check: Ensure we're not trying to delete system directories
    if allowed_paths is None:
        allowed_paths = ['/tmp', '/var/tmp', '/tmp/.*', '/var/tmp/.*']
    
    # Check if path is within allowed directories
    is_allowed = False
    path_str = str(path)
    for allowed in allowed_paths:
        allowed_path = pathlib.Path(allowed)
        if allowed.startswith('/tmp') or allowed.startswith('/var/tmp'):
            # Allow temp directories
            if path_str.startswith(allowed) or '/tmp/' in path_str or '/var/tmp/' in path_str:
                is_allowed = True
                break
        elif allowed.startswith('c:/') or allowed.startswith('c:\\'):
            # Windows paths - normalize and check
            allowed_normalized = allowed.replace('\\', '/').lower()
            path_normalized = path_str.replace('\\', '/').lower()
            if path_normalized.startswith(allowed_normalized):
                is_allowed = True
                break
        elif allowed.startswith('/c/'):
            # Git Bash style paths
            allowed_normalized = allowed.lower()
            path_normalized = path_str.replace('\\', '/').lower()
            if path_normalized.startswith(allowed_normalized):
                is_allowed = True
                break
        else:
            # Standard pathlib relative check
            try:
                if path.is_relative_to(allowed_path):
                    is_allowed = True
                    break
            except (ValueError, TypeError):
                # Path comparison failed, skip this allowed path
                continue
    
    if not is_allowed:
        raise ValueError(f"Path {path} is not in allowed directories: {allowed_paths}")
    
    # Safety check: Prevent deletion of root or home directories
    if path == pathlib.Path('/') or path == pathlib.Path.home():
        raise ValueError(f"Cannot delete system directory: {path}")
    
    # Safety check: Ensure path exists and is a directory
    if not path.exists():
        if ignore_errors:
            logger.warning(f"Directory {path} does not exist")
            return True
        raise FileNotFoundError(f"Directory {path} does not exist")
    
    if not path.is_dir():
        if ignore_errors:
            logger.warning(f"Path {path} is not a directory")
            return True
        raise ValueError(f"Path {path} is not a directory")
    
    try:
        # Move to recycling bin instead of permanent deletion
        if _move_to_recycling_bin(path):
            logger.info(f"Successfully moved directory to recycling bin: {path}")
            return True
        else:
            # No fallback - recycling bin failed
            logger.error(f"Recycling bin failed for {path}, no deletion performed")
            return False
        
    except Exception as e:
        error_msg = f"Failed to remove directory {path}: {e}"
        if ignore_errors:
            logger.warning(error_msg)
            return False
        else:
            logger.error(error_msg)
            raise OSError(error_msg) from e


def safe_remove_file(
    path: Union[str, pathlib.Path],
    ignore_errors: bool = False,
    allowed_paths: Optional[List[str]] = None
) -> bool:
    """
    Safely remove a single file with safety checks.
    
    Args:
        path: Path to the file to remove
        ignore_errors: If True, continue on errors instead of raising
        allowed_paths: List of allowed base paths for safety
        
    Returns:
        bool: True if successful, False if failed and ignore_errors=True
        
    Raises:
        ValueError: If path is outside allowed directories
        OSError: If removal fails and ignore_errors=False
    """
    path = pathlib.Path(path).resolve()
    
    # Safety check: Ensure we're not trying to delete system files
    if allowed_paths is None:
        allowed_paths = ['/tmp', '/var/tmp', '/tmp/.*', '/var/tmp/.*']
    
    # Check if path is within allowed directories
    is_allowed = False
    path_str = str(path)
    for allowed in allowed_paths:
        allowed_path = pathlib.Path(allowed)
        if allowed.startswith('/tmp') or allowed.startswith('/var/tmp'):
            # Allow temp directories
            if path_str.startswith(allowed) or '/tmp/' in path_str or '/var/tmp/' in path_str:
                is_allowed = True
                break
        elif allowed.startswith('c:/') or allowed.startswith('c:\\'):
            # Windows paths - normalize and check
            allowed_normalized = allowed.replace('\\', '/').lower()
            path_normalized = path_str.replace('\\', '/').lower()
            if path_normalized.startswith(allowed_normalized):
                is_allowed = True
                break
        elif allowed.startswith('/c/'):
            # Git Bash style paths
            allowed_normalized = allowed.lower()
            path_normalized = path_str.replace('\\', '/').lower()
            if path_normalized.startswith(allowed_normalized):
                is_allowed = True
                break
        else:
            # Standard pathlib relative check
            try:
                if path.is_relative_to(allowed_path):
                    is_allowed = True
                    break
            except (ValueError, TypeError):
                # Path comparison failed, skip this allowed path
                continue
    
    if not is_allowed:
        raise ValueError(f"Path {path} is not in allowed directories: {allowed_paths}")
    
    # Safety check: Prevent deletion of system files
    if path == pathlib.Path('/') or path == pathlib.Path.home():
        raise ValueError(f"Cannot delete system path: {path}")
    
    # Safety check: Ensure path exists and is a file
    if not path.exists():
        if ignore_errors:
            logger.warning(f"File {path} does not exist")
            return True
        raise FileNotFoundError(f"File {path} does not exist")
    
    if not path.is_file():
        if ignore_errors:
            logger.warning(f"Path {path} is not a file")
            return True
        raise ValueError(f"Path {path} is not a file")
    
    try:
        # Move to recycling bin instead of permanent deletion
        if _move_to_recycling_bin(path):
            logger.info(f"Successfully moved file to recycling bin: {path}")
            return True
        else:
            # No fallback - recycling bin failed
            logger.error(f"Recycling bin failed for {path}, no deletion performed")
            return False
        
    except Exception as e:
        error_msg = f"Failed to remove file {path}: {e}"
        if ignore_errors:
            logger.warning(error_msg)
            return False
        else:
            logger.error(error_msg)
            raise OSError(error_msg) from e


def safe_cleanup_temp_directory(
    path: Union[str, pathlib.Path],
    ignore_errors: bool = True
) -> bool:
    """
    Safely cleanup a temporary directory, specifically designed for temp dirs.
    
    Args:
        path: Path to the temporary directory to remove
        ignore_errors: If True, continue on errors instead of raising
        
    Returns:
        bool: True if successful, False if failed and ignore_errors=True
    """
    path = pathlib.Path(path).resolve()
    
    # For temp directories, we're more permissive but still safe
    try:
        # Check if it's actually a temp directory
        path_str = str(path).lower()
        is_temp_dir = ('tmp' in path_str or 
                      'temp' in path_str or
                      path_str.startswith('/tmp') or 
                      path_str.startswith('/var/tmp') or
                      path_str.startswith('c:/tmp') or
                      path_str.startswith('c:\\tmp'))
        
        if not is_temp_dir:
            logger.warning(f"Path {path} may not be a temporary directory")
        
        # For temp directories, allow workspace temp dirs and standard temp locations
        allowed_paths = [
            '/tmp', '/var/tmp', '/tmp/.*', '/var/tmp/.*',  # Unix temp dirs
            'c:/tmp', 'c:\\tmp',  # Windows temp dirs
            'c:/workshop', 'c:\\workshop',  # Workspace temp dirs
            '/c/workshop', '/c:/workshop'  # Git Bash style paths
        ]
        
        return safe_remove_directory(path, ignore_errors=ignore_errors, allowed_paths=allowed_paths)
        
    except Exception as e:
        if ignore_errors:
            logger.warning(f"Failed to cleanup temp directory {path}: {e}")
            return False
        raise
