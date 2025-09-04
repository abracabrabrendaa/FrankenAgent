#!/usr/bin/env python3
"""
Current Agent Creation System Tests
Tests the actual agent creation workflow and pipeline components currently in use.
"""

import os
import sys
import traceback
import asyncio
from typing import Dict, Any

def test_1_current_baseagent_interface():
    """Test 1: Current BaseAgent Interface Test"""
    print("\n" + "="*60)
    print("TEST 1: Current BaseAgent Interface Test")
    print("="*60)
    
    try:
        # Test current core BaseAgent interface
        print("Testing current core BaseAgent interface...")
        from core.agents.core.infra.agno_base import BaseAgent
        
        # Test if we can create a simple agent class with current interface
        class TestCurrentAgent(BaseAgent):
            async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
                user_text = ctx.get("user_text", "")
                return {
                    "reply": f"Current interface test successful: {user_text}",
                    "metadata": {"test": True, "interface": "current"}
                }
        
        print("✅ Test agent class created successfully with current interface")
        
        # Test if we can instantiate the agent
        agent = TestCurrentAgent(
            name="TestCurrentAgent",
            role="Test Agent", 
            goal="Test current BaseAgent interface"
        )
        print("✅ Test agent instantiated successfully")
        
        # Test metadata method
        metadata = agent.get_metadata()
        print(f"✅ Agent metadata: {metadata}")
        
        # Test async _brain method
        test_ctx = {"user_text": "test input"}
        result = asyncio.run(agent._brain(test_ctx))
        print(f"✅ Agent _brain method works: {result}")
        
        return True
        
    except Exception as e:
        print(f"❌ Current BaseAgent interface test failed: {e}")
        traceback.print_exc()
        return False

def test_2_agent_pipeline_function():
    """Test 2: Current Agent Pipeline Function Test"""
    print("\n" + "="*60)
    print("TEST 2: Current Agent Pipeline Function Test")
    print("="*60)
    
    try:
        from core.agents.core.infra.agent_create.agent_pipeline import register_generated_agent
        
        # Test data with current BaseAgent interface
        test_code = '''
from core.agents.core.infra.agno_base import BaseAgent

class TestPipelineAgent(BaseAgent):
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        user_text = ctx.get("user_text", "")
        return {
            "reply": f"Pipeline test successful: {user_text}",
            "metadata": {"test": True, "interface": "current"}
        }
    
    def __init__(self):
        super().__init__(
            name="TestPipelineAgent",
            role="Pipeline Test Agent", 
            goal="Test agent for current pipeline"
        )
'''
        
        test_metadata = {
            "agent_name": "test_pipeline_agent",
            "goal": "Test agent for current pipeline",
            "version": "v1",
            "tools": []
        }
        
        print("Running register_generated_agent with current interface...")
        file_path = register_generated_agent(test_code, test_metadata, "corev2")
        print(f"✅ Pipeline completed. File path: {file_path}")
        
        # Verify file exists
        if os.path.exists(file_path):
            print("✅ File exists after pipeline")
            
            # Check file contents
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"✅ File content length: {len(content)} characters")
                print(f"✅ File contains current BaseAgent import: {'from corev2.agents.agno_base import BaseAgent' in content}")
                print(f"✅ File contains async _brain method: {'async def _brain' in content}")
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
        print(f"❌ Current agent pipeline test failed: {e}")
        traceback.print_exc()
        return False

async def test_3_workflow_tool_integration():
    """Test 3: Current Workflow Tool Integration Test"""
    print("\n" + "="*60)
    print("TEST 3: Current Workflow Tool Integration Test")
    print("="*60)
    
    try:
        from core.frameworks.langgraph.node_types.tool_nodes.wrappers.agent_registration_tool import build_agent_registration
        
        # Test data with current BaseAgent interface
        test_data = {
            "code": '''
from core.agents.core.infra.agno_base import BaseAgent

class TestWorkflowAgent(BaseAgent):
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        user_text = ctx.get("user_text", "")
        return {
            "reply": f"Workflow test successful: {user_text}",
            "metadata": {"test": True, "interface": "current"}
        }
    
    def __init__(self):
        super().__init__(
            name="TestWorkflowAgent",
            role="Workflow Test Agent", 
            goal="Test agent for workflow integration"
        )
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
        
        # Create tool instance using current builder
        tool_config = {"api_base": "http://localhost:8000", "timeout": 30.0}
        tool = build_agent_registration(tool_config)
        print("✅ Agent registration tool created successfully")
        
        # Test tool execution
        test_ctx = {
            "thread_id": "test_thread",
            "code": test_data["code"],
            "metadata": test_data["metadata"],
            "verdict": test_data["verdict"]
        }
        
        print("Running tool execution...")
        result = await tool(test_ctx)
        print(f"✅ Tool execution completed: {result}")
        
        if result.get("outputs", {}).get("registration_status") == "success":
            print("✅ Tool returned success status")
            return True
        else:
            print(f"❌ Tool returned error: {result}")
            return False
        
    except Exception as e:
        print(f"❌ Current workflow tool test failed: {e}")
        traceback.print_exc()
        return False

def test_4_agent_creation_workflow():
    """Test 4: Current Agent Creation Workflow Test"""
    print("\n" + "="*60)
    print("TEST 4: Current Agent Creation Workflow Test")
    print("="*60)
    
    try:
        # Test if the current workflow configuration is valid
        from core.workflows.main.utils.workflow_config import WorkflowConfigLoader
        
        workflow_name = "agent_creation_with_hitl_mock"
        print(f"Testing workflow: {workflow_name}")
        
        # Load workflow config
        config_loader = WorkflowConfigLoader()
        workflow_config = config_loader.load_workflow(workflow_name)
        if workflow_config:
            print("✅ Workflow config loaded successfully")
            print(f"✅ Workflow has {len(workflow_config.nodes or [])} nodes")
            print(f"✅ Workflow has {len(workflow_config.edges or [])} edges")
        else:
            print("❌ Failed to load workflow config")
            return False
        
        # Check if required agents exist in config
        required_agents_config = ["designer_agent", "coder_agent", "qa_agent_v2"]
        from core.config.global_agent_config import get_global_config
        global_config = get_global_config()
        
        for agent_name in required_agents_config:
            if agent_name in global_config.config.get("master", {}):
                print(f"✅ Required agent {agent_name} found in config")
            else:
                print(f"⚠️  Agent {agent_name} not found in config (may need to be added)")
        
        # Check if v2 agent files exist
        required_v2_agents = ["designer_agent_v2", "coder_agent_v2", "qa_agent_v2"]
        v2_agent_dir = "core/agents/master"
        
        for agent_name in required_v2_agents:
            agent_file = f"{v2_agent_dir}/{agent_name}.py"
            if os.path.exists(agent_file):
                print(f"✅ V2 agent file exists: {agent_file}")
            else:
                print(f"❌ V2 agent file missing: {agent_file}")
                return False
        
        print("✅ All required v2 agent files exist")
        return True
        
    except Exception as e:
        print(f"❌ Current workflow test failed: {e}")
        traceback.print_exc()
        return False

def test_5_directory_structure():
    """Test 5: Current Directory Structure Test"""
    print("\n" + "="*60)
    print("TEST 5: Current Directory Structure Test")
    print("="*60)
    
    try:
        # Check current directory structure
        core_dir = "core/agents/generated"
        
        # Check core directory
        if not os.path.exists(core_dir):
            print(f"❌ Directory does not exist: {core_dir}")
            print("Creating directory...")
            os.makedirs(core_dir, exist_ok=True)
            print(f"✅ Created directory: {core_dir}")
        else:
            print(f"✅ Directory exists: {core_dir}")
        
        # Check core directory
        if not os.path.exists(core_dir):
            print(f"❌ Directory does not exist: {core_dir}")
            print("Creating directory...")
            os.makedirs(core_dir, exist_ok=True)
            print(f"✅ Created directory: {core_dir}")
        else:
            print(f"✅ Directory exists: {core_dir}")
        
        # Check if directories are writable
        for test_dir in [corev2_dir, core_dir]:
            test_file = os.path.join(test_dir, "test_write.tmp")
            try:
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
                print(f"✅ Directory {test_dir} is writable")
            except Exception as e:
                print(f"❌ Directory {test_dir} is not writable: {e}")
                return False
        
        # List existing files
        for test_dir in [corev2_dir, core_dir]:
            files = os.listdir(test_dir)
            print(f"Files in {test_dir}: {files}")
        
        return True
        
    except Exception as e:
        print(f"❌ Directory structure test failed: {e}")
        traceback.print_exc()
        return False

def main():
    """Run all current system tests"""
    print("CURRENT AGENT CREATION SYSTEM TESTS")
    print("="*60)
    
    tests = [
        ("Current BaseAgent Interface", test_1_current_baseagent_interface),
        ("Current Agent Pipeline", test_2_agent_pipeline_function),
        ("Current Workflow Tool", test_3_workflow_tool_integration),
        ("Current Workflow Config", test_4_agent_creation_workflow),
        ("Current Directory Structure", test_5_directory_structure),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = asyncio.run(test_func())
            else:
                result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*60)
    print("CURRENT SYSTEM TEST RESULTS SUMMARY")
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
        print("🎉 All current system tests passed! The agent creation system is working.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 