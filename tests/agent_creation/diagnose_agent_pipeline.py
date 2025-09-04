#!/usr/bin/env python3
"""
Agent Pipeline Diagnostic Tests
Tests each component of the agent creation pipeline to identify failures.
"""

import os
import sys
import importlib.util
import traceback
import asyncio
from typing import Dict, Any

def test_1_file_writing():
    """Test 1: Manual File Writing Test"""
    print("\n" + "="*60)
    print("TEST 1: Manual File Writing Test")
    print("="*60)
    
    try:
        from core.agents.core.infra.agent_writer import write_agent_file
        
        # Test data
        test_code = '''
from corev2.agents.agno_base import BaseAgent

class TestDiagnosticAgent(BaseAgent):
    def _brain(self, text_input: str) -> str:
        return f"Diagnostic test successful: {text_input}"
    
    def _run(self, text_input: str) -> str:
        return self._brain(text_input)
'''
        
        test_metadata = {
            "agent_name": "test_diagnostic_agent",
            "goal": "Test agent for pipeline diagnostics",
            "version": "v1"
        }
        
        print(f"Writing test file with agent_type='corev2'...")
        file_path = write_agent_file(test_code, test_metadata, "corev2")
        print(f"✅ File written successfully: {file_path}")
        
        # Verify file exists
        if os.path.exists(file_path):
            print(f"✅ File exists on disk: {file_path}")
            
            # Read and display file contents
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"✅ File content length: {len(content)} characters")
                print(f"✅ File contains BaseAgent import: {'from corev2.agents.agno_base import BaseAgent' in content}")
        else:
            print(f"❌ File does not exist: {file_path}")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ File writing test failed: {e}")
        traceback.print_exc()
        return False

def test_2_import_validation():
    """Test 2: Import Validation Test"""
    print("\n" + "="*60)
    print("TEST 2: Import Validation Test")
    print("="*60)
    
    try:
        # Test if corev2 BaseAgent can be imported
        print("Testing corev2 BaseAgent import...")
        from corev2.agents.agno_base import BaseAgent
        print("✅ corev2 BaseAgent imported successfully")
        
        # Test if we can create a simple agent class
        class TestImportAgent(BaseAgent):
            def _brain(self, text_input: str) -> str:
                return f"Import test: {text_input}"
            
            def _run(self, text_input: str) -> str:
                return self._brain(text_input)
        
        print("✅ Test agent class created successfully")
        
        # Test if we can instantiate the agent
        agent = TestImportAgent()
        print("✅ Test agent instantiated successfully")
        
        # Test if the agent can run
        result = agent._run("test input")
        print(f"✅ Agent run successful: {result}")
        
        return True
        
    except Exception as e:
        print(f"❌ Import validation test failed: {e}")
        traceback.print_exc()
        return False

def test_3_file_import():
    """Test 3: File Import Test"""
    print("\n" + "="*60)
    print("TEST 3: File Import Test")
    print("="*60)
    
    try:
        # Check if test file exists
        test_file_path = "corev2/agents/generatedv2/test_diagnostic_agent_v1.py"
        
        if not os.path.exists(test_file_path):
            print(f"❌ Test file not found: {test_file_path}")
            print("Running file writing test first...")
            if not test_1_file_writing():
                return False
        
        print(f"Testing import of: {test_file_path}")
        
        # Import the file using importlib
        spec = importlib.util.spec_from_file_location("test_diagnostic_agent", test_file_path)
        if spec is None or spec.loader is None:
            print(f"❌ Failed to create spec for: {test_file_path}")
            return False
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print("✅ File imported successfully")
        
        # Look for agent class
        agent_class = None
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and 
                hasattr(attr, '__bases__') and 
                any('BaseAgent' in str(base) for base in attr.__bases__)):
                agent_class = attr
                break
        
        if agent_class:
            print(f"✅ Found agent class: {agent_class.__name__}")
            
            # Test instantiation
            agent = agent_class()
            print("✅ Agent instantiated successfully")
            
            # Test running
            result = agent._run("test input")
            print(f"✅ Agent run successful: {result}")
        else:
            print("❌ No agent class found in imported file")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ File import test failed: {e}")
        traceback.print_exc()
        return False

def test_4_registry_discovery():
    """Test 4: Registry Discovery Test"""
    print("\n" + "="*60)
    print("TEST 4: Registry Discovery Test")
    print("="*60)
    
    try:
        from core.agents.updated_registry import get_registry
        from core.agents.updated_registry.unified_agent_loader import load_all_agents
        
        print("Getting registry...")
        registry = get_registry()
        print("✅ Registry obtained")
        
        # Clear registry for clean test
        registry.clear()
        print("✅ Registry cleared")
        
        # Check current agents
        agents_before = registry.list_agents()
        print(f"Agents before discovery: {agents_before}")
        
        # Run discovery
        print("Running agent discovery...")
        registered = load_all_agents(registry)
        print(f"✅ Discovery completed. Registered: {registered}")
        
        # Check agents after discovery
        agents_after = registry.list_agents()
        print(f"Agents after discovery: {agents_after}")
        
        # Check if our test agent was discovered
        if "test_diagnostic_agent" in agents_after:
            print("✅ Test agent discovered by registry")
            
            # Try to get metadata
            metadata = registry.get_agent_metadata("test_diagnostic_agent")
            if metadata:
                print(f"✅ Agent metadata retrieved: {metadata.name}")
            else:
                print("❌ Agent metadata not found")
                return False
        else:
            print("❌ Test agent not discovered by registry")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Registry discovery test failed: {e}")
        traceback.print_exc()
        return False

def test_5_end_to_end_pipeline():
    """Test 5: End-to-End Pipeline Test"""
    print("\n" + "="*60)
    print("TEST 5: End-to-End Pipeline Test")
    print("="*60)
    
    try:
        from core.agents.core.infra.agent_pipeline import register_generated_agent
        
        # Test data
        test_code = '''
from corev2.agents.agno_base import BaseAgent

class TestPipelineAgent(BaseAgent):
    def _brain(self, text_input: str) -> str:
        return f"Pipeline test successful: {text_input}"
    
    def _run(self, text_input: str) -> str:
        return self._brain(text_input)
'''
        
        test_metadata = {
            "agent_name": "test_pipeline_agent",
            "goal": "Test agent for end-to-end pipeline",
            "version": "v1",
            "tools": []
        }
        
        print("Running register_generated_agent...")
        file_path = register_generated_agent(test_code, test_metadata, "core")
        print(f"✅ Pipeline completed. File path: {file_path}")
        
        # Verify file exists
        if os.path.exists(file_path):
            print("✅ File exists after pipeline")
        else:
            print("❌ File does not exist after pipeline")
            return False
        
        # Check if agent is in global config
        from core.config.global_agent_config import get_global_config
        global_config = get_global_config()
        
        if "test_pipeline_agent" in global_config.config.get("generated", {}):
            print("✅ Agent added to global config")
        else:
            print("❌ Agent not found in global config")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ End-to-end pipeline test failed: {e}")
        traceback.print_exc()
        return False

async def test_6_workflow_tool():
    """Test 6: Workflow Tool Integration Test"""
    print("\n" + "="*60)
    print("TEST 6: Workflow Tool Integration Test")
    print("="*60)
    
    try:
        from core.tools.node_types.tool_nodes.wrappers.agent_registration_tool import AgentRegistrationTool
        
        # Create tool instance
        tool = AgentRegistrationTool()
        print("✅ AgentRegistrationTool created")
        
        # Test data
        test_data = {
            "code": '''
from corev2.agents.agno_base import BaseAgent

class TestWorkflowAgent(BaseAgent):
    def _brain(self, text_input: str) -> str:
        return f"Workflow test successful: {text_input}"
    
    def _run(self, text_input: str) -> str:
        return self._brain(text_input)
''',
            "metadata": {
                "agent_name": "test_workflow_agent",
                "goal": "Test agent for workflow integration",
                "version": "v1"
            },
            "verdict": "PASS",
            "user_decision": "N",
            "next_action": "should_continue"
        }
        
        print("Running tool.register_agent...")
        result = await tool.register_agent(test_data)
        print(f"✅ Tool execution completed: {result}")
        
        if result.get("status") == "success":
            print("✅ Tool returned success status")
            return True
        else:
            print(f"❌ Tool returned error: {result}")
            return False
        
    except Exception as e:
        print(f"❌ Workflow tool test failed: {e}")
        traceback.print_exc()
        return False

def test_7_directory_structure():
    """Test 7: Directory Structure Test"""
    print("\n" + "="*60)
    print("TEST 7: Directory Structure Test")
    print("="*60)
    
    try:
        # Check corev2 directory structure
        corev2_dir = "corev2/agents/generatedv2"
        
        if not os.path.exists(corev2_dir):
            print(f"❌ Directory does not exist: {corev2_dir}")
            print("Creating directory...")
            os.makedirs(corev2_dir, exist_ok=True)
            print(f"✅ Created directory: {corev2_dir}")
        else:
            print(f"✅ Directory exists: {corev2_dir}")
        
        # Check if directory is writable
        test_file = os.path.join(corev2_dir, "test_write.tmp")
        try:
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            print("✅ Directory is writable")
        except Exception as e:
            print(f"❌ Directory is not writable: {e}")
            return False
        
        # List existing files
        files = os.listdir(corev2_dir)
        print(f"Files in {corev2_dir}: {files}")
        
        return True
        
    except Exception as e:
        print(f"❌ Directory structure test failed: {e}")
        traceback.print_exc()
        return False

async def main():
    """Run all diagnostic tests"""
    print("AGENT PIPELINE DIAGNOSTIC TESTS")
    print("="*60)
    
    tests = [
        ("Directory Structure", test_7_directory_structure),
        ("File Writing", test_1_file_writing),
        ("Import Validation", test_2_import_validation),
        ("File Import", test_3_file_import),
        ("Registry Discovery", test_4_registry_discovery),
        ("End-to-End Pipeline", test_5_end_to_end_pipeline),
        ("Workflow Tool", test_6_workflow_tool),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*60)
    print("DIAGNOSTIC RESULTS SUMMARY")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! The pipeline should be working.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return failed == 0

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1) 