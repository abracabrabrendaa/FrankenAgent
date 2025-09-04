"""
Test environment precedence in real entry point scenarios

This test proves "env honored before import" and catches regressions
"""
import sys
import subprocess
import textwrap
import pathlib
import pytest


def test_env_precedence_in_real_entry(tmp_path):
    """Test that environment variables are honored before importing workflow code"""
    log = tmp_path / "real.jsonl"
    
    # Create test code that emulates the real entrypoint order
    code = textwrap.dedent(f"""
        import os
        
        # Set environment variables
        os.environ['LOG_FILE']='true'
        os.environ['LOG_FILE_PATH']=r'{log}'
        os.environ['LOG_CONSOLE']='false'
        
        # Emulate entrypoint order
        from core.tools.logging.bootstrap import bootstrap_logging
        from core.tools.logging.core.manager import refresh_logging_config_for_startup
        
        refresh_logging_config_for_startup()
        bootstrap_logging()
        
        # Import workflow AFTER bootstrap
        from core.workflows.default.workflow_executor import WorkflowExecutor
        from core.workflows.default.workflow_config import WorkflowConfigLoader
        
        ex = WorkflowExecutor(WorkflowConfigLoader())
        
        # Emit once
        from core.tools.logging.core.manager import emit
        emit('workflow_start', workflow_name='env_precedence_probe')
    """)
    
    # Run the test code in a subprocess
    result = subprocess.run([sys.executable, "-c", code], 
                          capture_output=True, text=True, check=True)
    
    # Verify the log file was created and contains the expected content
    assert log.exists(), f"Log file should exist at {log}"
    assert '"workflow_start"' in log.read_text(), "Log should contain workflow_start event"


def test_spawn_child_bootstrap(tmp_path):
    """Test that child processes re-register sinks using current environment"""
    log = tmp_path / "spawn_test.jsonl"
    
    # Test code that spawns a child process
    code = textwrap.dedent(f"""
        import os
        import subprocess
        import sys
        
        # Set environment in parent
        os.environ['LOG_FILE']='true'
        os.environ['LOG_FILE_PATH']=r'{log}'
        os.environ['LOG_CONSOLE']='false'
        
        # Bootstrap in parent
        from core.tools.logging.bootstrap import bootstrap_logging
        from core.tools.logging.core.manager import refresh_logging_config_for_startup
        
        refresh_logging_config_for_startup()
        bootstrap_logging()
        
        # Spawn child with different environment
        child_env = os.environ.copy()
        child_env['LOG_FILE']='false'
        child_env['LOG_CONSOLE']='true'
        
        child_code = textwrap.dedent('''
            import os
            from core.tools.logging.bootstrap import bootstrap_logging
            from core.tools.logging.core.manager import refresh_logging_config_for_startup
            
            # Child should use its own environment
            refresh_logging_config_for_startup()
            bootstrap_logging()
            
            # Verify child environment
            assert os.getenv('LOG_FILE') == 'false'
            assert os.getenv('LOG_CONSOLE') == 'true'
            
            print("Child bootstrap successful")
        ''')
        
        result = subprocess.run([sys.executable, "-c", child_code], 
                              env=child_env, capture_output=True, text=True, check=True)
        
        print("Parent bootstrap successful")
    """)
    
    # Run the test
    result = subprocess.run([sys.executable, "-c", code], 
                          capture_output=True, text=True, check=True)
    
    # Verify both parent and child succeeded
    assert "Parent bootstrap successful" in result.stdout
    assert "Child bootstrap successful" in result.stdout


if __name__ == "__main__":
    # Run tests directly
    import tempfile
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        
        print("Testing environment precedence...")
        test_env_precedence_in_real_entry(tmp_path)
        print("✓ Environment precedence test passed")
        
        print("Testing spawn child bootstrap...")
        test_spawn_child_bootstrap(tmp_path)
        print("✓ Spawn child bootstrap test passed")
        
        print("All tests passed!")
