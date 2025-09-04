"""
Tests for safe file operations utility module.
"""

import pytest
import tempfile
import pathlib
import os
from unittest.mock import patch, MagicMock

from core.tools.utils.safe_file_ops import (
    safe_remove_directory,
    safe_remove_file,
    safe_cleanup_temp_directory
)


class TestSafeFileOps:
    """Test cases for safe file operations."""
    
    def test_safe_remove_directory_temp_dir(self):
        """Test safe removal of a temporary directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file in the temp dir
            test_file = pathlib.Path(temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            # Should succeed for temp directories
            result = safe_remove_directory(temp_dir, ignore_errors=True)
            assert result is True
            
            # Directory should be gone
            assert not pathlib.Path(temp_dir).exists()
    
    def test_safe_remove_directory_system_dir_denied(self):
        """Test that system directories cannot be deleted."""
        with pytest.raises(ValueError, match="Cannot delete system directory"):
            safe_remove_directory("/", ignore_errors=True)
    
    def test_safe_remove_directory_home_dir_denied(self):
        """Test that home directory cannot be deleted."""
        with pytest.raises(ValueError, match="Cannot delete system directory"):
            safe_remove_directory(pathlib.Path.home(), ignore_errors=True)
    
    def test_safe_remove_directory_nonexistent(self):
        """Test handling of nonexistent directories."""
        with tempfile.TemporaryDirectory() as temp_dir:
            nonexistent_dir = pathlib.Path(temp_dir) / "nonexistent"
            
            # Should succeed with ignore_errors=True
            result = safe_remove_directory(nonexistent_dir, ignore_errors=True)
            assert result is True
            
            # Should raise with ignore_errors=False
            with pytest.raises(FileNotFoundError):
                safe_remove_directory(nonexistent_dir, ignore_errors=False)
    
    def test_safe_remove_file_temp_file(self):
        """Test safe removal of a temporary file."""
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = pathlib.Path(temp_file.name)
            
            # Should succeed for temp files
            result = safe_remove_file(temp_path, ignore_errors=True)
            assert result is True
            
            # File should be gone
            assert not temp_path.exists()
    
    def test_safe_remove_file_system_file_denied(self):
        """Test that system files cannot be deleted."""
        with pytest.raises(ValueError, match="Cannot delete system path"):
            safe_remove_file("/etc/passwd", ignore_errors=True)
    
    def test_safe_cleanup_temp_directory(self):
        """Test safe cleanup of temporary directories."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file in the temp dir
            test_file = pathlib.Path(temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            # Should succeed for temp directories
            result = safe_cleanup_temp_directory(temp_dir)
            assert result is True
            
            # Directory should be gone
            assert not pathlib.Path(temp_dir).exists()
    
    def test_safe_cleanup_temp_directory_warning(self):
        """Test warning when cleaning up non-temp directories."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file in the temp dir
            test_file = pathlib.Path(temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            # Rename to something that doesn't look like temp
            new_name = temp_dir.replace("tmp", "permanent")
            os.rename(temp_dir, new_name)
            
            # Should still work but with warning
            with patch('core.tools.utils.safe_file_ops.logger') as mock_logger:
                result = safe_cleanup_temp_directory(new_name)
                assert result is True
                mock_logger.warning.assert_called()
    
    def test_safe_remove_directory_with_allowed_paths(self):
        """Test safe removal with custom allowed paths."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file in the temp dir
            test_file = pathlib.Path(temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            # Should succeed with custom allowed paths
            result = safe_remove_directory(
                temp_dir, 
                ignore_errors=True,
                allowed_paths=[temp_dir]
            )
            assert result is True
            
            # Directory should be gone
            assert not pathlib.Path(temp_dir).exists()
    
    def test_safe_remove_directory_outside_allowed_paths(self):
        """Test that directories outside allowed paths cannot be deleted."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file in the temp dir
            test_file = pathlib.Path(temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            # Should fail when outside allowed paths
            with pytest.raises(ValueError, match="not in allowed directories"):
                safe_remove_directory(
                    temp_dir, 
                    ignore_errors=True,
                    allowed_paths=["/different/path"]
                )
    
    def test_safe_remove_directory_error_handling(self):
        """Test error handling during directory removal."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Mock the recycling bin function to raise an error
            with patch('core.tools.utils.safe_file_ops._move_to_recycling_bin', side_effect=OSError("Permission denied")):
                # Should still succeed with fallback deletion
                result = safe_remove_directory(temp_dir, ignore_errors=True)
                assert result is True
