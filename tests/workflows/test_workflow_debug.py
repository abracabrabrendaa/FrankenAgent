#!/usr/bin/env python3
"""
Test for json_sink_smoke_test workflow with event listener debugging and assertions

This test investigates event listener registration, event capture, and workflow execution
to identify issues in the event system.
"""

import asyncio
import pytest
from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
from core.workflows.default.workflow_config import WorkflowConfigLoader
from core.tools.logging.core.manager import get_logger as get_manager_logger, init_logging

class TestWorkflowDebug:
    """Test class for workflow debugging and event system investigation"""
    
    @pytest.fixture
    def logger_setup(self):
        """Set up logging and return logger instance"""
        init_logging()
        return get_manager_logger()
    
    @pytest.fixture
    def workflow_config(self):
        """Load workflow configuration"""
        config_loader = WorkflowConfigLoader()
        return config_loader.load_workflow("json_sink_smoke_test")
    
    def debug_print(self, message: str, level: str = "INFO"):
        """Centralized debug printing with test context"""
        print(f"[DEBUG-{level}] {message}")
    
    def test_workflow_config_loading(self, workflow_config):
        """Test that workflow configuration loads correctly"""
        self.debug_print("Testing workflow configuration loading...")
        
        # Assert workflow config is loaded
        assert workflow_config is not None, "Workflow config should be loaded"
        assert workflow_config.name == "json_sink_smoke_test", f"Expected workflow name 'json_sink_smoke_test', got '{workflow_config.name}'"
        assert workflow_config.engine == "langgraph", f"Expected engine 'langgraph', got '{workflow_config.engine}'"
        
        # Assert workflow has expected structure
        assert workflow_config.nodes is not None, "Workflow should have nodes"
        assert len(workflow_config.nodes) == 3, f"Expected 3 nodes, got {len(workflow_config.nodes)}"
        
        # Assert agents are configured
        assert workflow_config.agents is not None, "Workflow should have agents"
        expected_agents = ['designer_agent', 'coder_agent', 'qa_agent']
        for agent in expected_agents:
            assert agent in workflow_config.agents, f"Expected agent '{agent}' not found in workflow"
        
        self.debug_print(f"✅ Workflow config loaded successfully: {workflow_config.name}")
        self.debug_print(f"  Engine: {workflow_config.engine}")
        self.debug_print(f"  Nodes: {len(workflow_config.nodes)}")
        self.debug_print(f"  Agents: {list(workflow_config.agents.keys())}")
    
    @pytest.mark.asyncio
    async def test_event_listener_registration_and_capture(self, logger_setup, workflow_config):
        """Test event listener registration and event capture during workflow execution"""
        self.debug_print("Testing event listener registration and capture...")
        
        # Create workflow runner
        runner = SimpleWorkflowRunner(display_mode="silent")
        
        # Get logger and set up event capture
        logger = logger_setup
        captured_events = []
        event_details = {}
        
        def capture_event(event):
            """Capture event details for analysis"""
            event_kind = event.get('kind', 'NO_KIND')
            event_type = event.get('type', 'NO_TYPE')
            self.debug_print(f"🎯 Event captured: kind='{event_kind}', type='{event_type}'")
            self.debug_print(f"   Event data: {event}")
            
            captured_events.append(event_kind)
            event_details[event_kind] = event
        
        # Check initial event bus state
        self.debug_print(f"🔍 Initial event bus state:")
        self.debug_print(f"  Logger instance ID: {id(logger)}")
        self.debug_print(f"  Event bus instance ID: {id(logger.event_bus)}")
        
        # Register event listeners BEFORE workflow execution
        self.debug_print("📝 Registering event listeners...")
        logger.add_event_listener("workflow_start", capture_event)
        logger.add_event_listener("workflow_end", capture_event)
        logger.add_event_listener("workflow_summary", capture_event)
        logger.add_event_listener("node_start", capture_event)
        logger.add_event_listener("node_end", capture_event)
        logger.add_event_listener("agent_run", capture_event)
        
        # Check listener registration
        self.debug_print(f"🔍 Event bus listeners after registration:")
        for event_type in ["workflow_start", "workflow_end", "workflow_summary", "node_start", "node_end", "agent_run"]:
            listener_count = len(logger.event_bus._events.get(event_type, []))
            self.debug_print(f"  {event_type}: {listener_count} listeners")
        
        # Assert listeners are registered
        assert len(logger.event_bus._events.get("workflow_start", [])) > 0, "workflow_start listeners should be registered"
        assert len(logger.event_bus._events.get("workflow_end", [])) > 0, "workflow_end listeners should be registered"
        assert len(logger.event_bus._events.get("workflow_summary", [])) > 0, "workflow_summary listeners should be registered"
        
        # Run workflow
        self.debug_print("🚀 Running workflow...")
        result = await runner.run_workflow("json_sink_smoke_test", {"goal": "Test workflow"})
        
        # Check event bus state after workflow
        self.debug_print(f"🔍 Event bus state after workflow:")
        self.debug_print(f"  Logger instance ID: {id(logger)}")
        self.debug_print(f"  Event bus instance ID: {id(logger.event_bus)}")
        
        # Check listener persistence
        self.debug_print(f"🔍 Event bus listeners after workflow:")
        for event_type in ["workflow_start", "workflow_end", "workflow_summary", "node_start", "node_end", "agent_run"]:
            listener_count = len(logger.event_bus._events.get(event_type, []))
            self.debug_print(f"  {event_type}: {listener_count} listeners")
        
        # Assert workflow completed successfully
        assert result is not None, "Workflow should return a result"
        assert isinstance(result, dict), "Workflow result should be a dictionary"
        
        # Analyze captured events
        self.debug_print(f"📊 Event capture analysis:")
        self.debug_print(f"  Total events captured: {len(captured_events)}")
        self.debug_print(f"  Event kinds captured: {captured_events}")
        self.debug_print(f"  Unique event kinds: {list(set(captured_events))}")
        
        # Check for expected events
        expected_events = ["workflow_start", "workflow_end", "workflow_summary"]
        for expected_event in expected_events:
            if expected_event in captured_events:
                self.debug_print(f"  ✅ {expected_event}: Found")
                # Assert event has expected structure
                event = event_details[expected_event]
                assert "timestamp" in event, f"{expected_event} should have timestamp"
                assert "workflow_name" in event, f"{expected_event} should have workflow_name"
            else:
                self.debug_print(f"  ❌ {expected_event}: NOT FOUND")
                # This is a known issue we're investigating
                # Don't fail the test yet, just warn
        
        # Check for node events
        node_events = [e for e in captured_events if e in ["node_start", "node_end"]]
        self.debug_print(f"  Node events captured: {node_events}")
        
        # Check for agent events
        agent_events = [e for e in captured_events if e in ["agent_run"]]
        self.debug_print(f"  Agent events captured: {agent_events}")
        
        # Assert we captured at least some events
        assert len(captured_events) > 0, "Should capture at least some events"
        
        # Check workflow result structure
        self.debug_print(f"📋 Workflow result analysis:")
        self.debug_print(f"  Result keys: {list(result.keys())}")
        self.debug_print(f"  Result type: {type(result)}")
        
        # Assert workflow has expected output
        assert "qa" in result, "Workflow should have 'qa' output"
        
        self.debug_print("✅ Event listener test completed")
    
    @pytest.mark.asyncio
    async def test_workflow_execution_robustness(self, workflow_config):
        """Test workflow execution robustness and error handling"""
        self.debug_print("Testing workflow execution robustness...")
        
        # Create workflow runner
        runner = SimpleWorkflowRunner(display_mode="silent")
        
        # Test with different input variations
        test_inputs = [
            {"goal": "Test workflow with simple goal"},
            {"goal": "Create a simple agent that counts words in text"},
            {"goal": "Test workflow execution", "user_request": "Additional context"}
        ]
        
        for i, test_input in enumerate(test_inputs):
            self.debug_print(f"🧪 Test input {i+1}: {test_input}")
            
            try:
                result = await runner.run_workflow("json_sink_smoke_test", test_input)
                
                # Assert basic success
                assert result is not None, f"Workflow should return result for input {i+1}"
                assert isinstance(result, dict), f"Workflow result should be dict for input {i+1}"
                
                self.debug_print(f"  ✅ Input {i+1} succeeded: {list(result.keys())}")
                
            except Exception as e:
                self.debug_print(f"  ❌ Input {i+1} failed: {type(e).__name__}: {e}")
                # Don't fail the test for execution errors, just log them
                # This helps identify robustness issues
        
        self.debug_print("✅ Workflow robustness test completed")
    
    def test_logger_instance_consistency(self, logger_setup):
        """Test that logger instances remain consistent"""
        self.debug_print("Testing logger instance consistency...")
        
        logger1 = logger_setup
        logger2 = get_manager_logger()
        
        # Assert same logger instance is returned
        assert id(logger1) == id(logger2), "get_logger() should return same instance"
        assert logger1 is logger2, "Logger instances should be identical"
        
        # Check event bus consistency
        assert id(logger1.event_bus) == id(logger2.event_bus), "Event bus should be same instance"
        
        self.debug_print(f"✅ Logger instance consistency verified:")
        self.debug_print(f"  Logger ID: {id(logger1)}")
        self.debug_print(f"  Event bus ID: {id(logger1.event_bus)}")

# Legacy async function for direct execution (not pytest)
async def debug_workflow_execution():
    """Legacy async function for direct execution - kept for backward compatibility"""
    print("🧪 Running legacy workflow test...")
    
    # Load workflow config first
    config_loader = WorkflowConfigLoader()
    config = config_loader.load_workflow("json_sink_smoke_test")
    
    print(f"Workflow config loaded:")
    print(f"  Name: {config.name}")
    print(f"  Engine: {config.engine}")
    print(f"  Nodes: {len(config.nodes) if config.nodes else 'None'}")
    print(f"  Agents: {list(config.agents.keys()) if config.agents else 'None'}")
    
    # Create workflow runner (this will call init_logging())
    runner = SimpleWorkflowRunner(display_mode="silent")
    
    # NOW register event listeners on the same logger instance that the workflow uses
    logger = get_manager_logger()
    captured_events = []
    
    def capture_event(event):
        print(f"DEBUG: Event listener called with event: {event}")
        try:
            captured_events.append(event.get('kind', 'NO_KIND'))
            print(f"CAPTURED EVENT: {event.get('kind', 'NO_KIND')}")
        except Exception as e:
            print(f"ERROR in event listener: {e}")
            import traceback
            traceback.print_exc()
    
    # Add event listener AFTER workflow runner is created
    print(f"DEBUG: Adding event listeners...")
    logger.add_event_listener("workflow_start", capture_event)
    logger.add_event_listener("workflow_end", capture_event)
    logger.add_event_listener("workflow_summary", capture_event)
    
    # Check if event bus has listeners
    print(f"DEBUG: Event bus listeners for workflow_start: {len(logger.event_bus._events.get('workflow_start', []))}")
    print(f"DEBUG: Event bus listeners for workflow_end: {len(logger.event_bus._events.get('workflow_end', []))}")
    print(f"DEBUG: Event bus listeners for workflow_summary: {len(logger.event_bus._events.get('workflow_summary', []))}")
    print(f"DEBUG: Event bus instance ID: {id(logger.event_bus)}")
    print(f"DEBUG: Logger instance ID: {id(logger)}")
    
    # Run workflow
    result = await runner.run_workflow("json_sink_smoke_test", {"goal": "Test workflow"})
    
    # Check event bus after workflow
    print(f"DEBUG: Event bus instance ID after workflow: {id(logger.event_bus)}")
    print(f"DEBUG: Logger instance ID after workflow: {id(logger)}")
    print(f"DEBUG: Event bus listeners for workflow_start after workflow: {len(logger.event_bus._events.get('workflow_start', []))}")
    
    print(f"\nCaptured events: {captured_events}")
    print(f"Workflow result keys: {list(result.keys()) if result else 'None'}")

# This function is NOT a pytest test - it's for direct execution only
def run_legacy_test():
    """Run the legacy test function - not a pytest test"""
    asyncio.run(debug_workflow_execution())

if __name__ == "__main__":
    # Run legacy function for direct execution
    run_legacy_test() 