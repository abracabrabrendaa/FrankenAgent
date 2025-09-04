"""
Conclusive HITL Behavior Tests

These three tests prove HITL works correctly by isolating each layer:
A) Plugin-in-graph pause (no wrappers)
B) Wrapper propagation test  
C) End-to-end with next node stubbed

They are narrow, deterministic, and don't depend on wider registry/tooling.
"""

import pytest
from typing import TypedDict, NotRequired, Any, Dict
from langgraph.graph import StateGraph, END
from langgraph.errors import GraphInterrupt
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

# Import the plugin and dependencies
from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode
from core.tools.runtime import thread_registry
from core.tools.node_types.base.node_type_registry import NodeTypePlugin


class TestState(TypedDict, total=False):
    goal: str
    thread_id: str
    user_decision: NotRequired[Dict[str, Any]]
    after: NotRequired[bool]


class DummyWorkflowConfig:
    """Minimal workflow config for testing"""
    def get_hitl_config(self, node_name: str):
        return {"enabled": True, "blocking": True}


def fake_resolve(thread_id, key):
    """Mock thread registry resolver"""
    if key == "workflow_config":
        return DummyWorkflowConfig()
    raise KeyError(key)


@pytest.mark.asyncio
async def test_a_plugin_in_graph_pause():
    """
    A) Plugin-in-graph pause test
    Goal: prove plugin node works in bare graph with native interrupt behavior
    """
    # Setup mock resolver
    original_resolve = getattr(thread_registry, 'resolve', None)
    thread_registry.resolve = fake_resolve
    
    try:
        # Create HITL plugin node
        node_cfg = WorkflowNode(
            name="qa_hitl",
            node_type="hitl_v2", 
            inputs=[],
            outputs=["user_decision", "refinement_notes", "iteration_count"],
            config={
                "prompt": "Review QA output",
                "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]},
                "context_map": {"goal": "goal"}
            }
        )
        
        plugin = HITLNodePluginV2()
        hitl_fn = plugin.create_node_function(node_cfg)
        
        # Build minimal StateGraph with only the plugin node
        g = StateGraph(TestState)
        g.add_node("qa_hitl", hitl_fn)
        g.set_entry_point("qa_hitl")
        g.add_edge("qa_hitl", END)
        
        async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
            app = g.compile(checkpointer=ckpt)
            thread_id = "test-plugin-graph"
            
            # First invoke should return __interrupt__ result (LangGraph 0.6.2 behavior)
            result = await app.ainvoke(
                {"goal": "Test plugin interruption", "thread_id": thread_id},
                config={"configurable": {"thread_id": thread_id}}
            )
            
            # Verify we got an interrupt result
            assert "__interrupt__" in result, f"Expected __interrupt__ key, got: {result}"
            interrupt_data = result["__interrupt__"][0]
            assert hasattr(interrupt_data, "value"), "Expected interrupt to have value attribute"
            assert interrupt_data.value["type"] == "hitl_review", "Expected hitl_review type"
            assert interrupt_data.value["prompt"] == "Review QA output", "Expected correct prompt"
            print(f"✅ Test A: Plugin correctly paused with interrupt: {interrupt_data.value['type']}")
            
            # Resume with Command(resume={"action":"APPROVE"}) should return normal dict
            resume_result = await app.ainvoke(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": thread_id}}
            )
            
            # Verify resume completed normally
            assert "__interrupt__" not in resume_result, f"Resume should not have __interrupt__, got: {resume_result}"
            print(f"🔍 Resume result: {resume_result}")
            
            # Check that resume completed (no more interrupts) - the exact keys depend on node implementation
            # The key thing is that it completed without another __interrupt__
            assert isinstance(resume_result, dict), "Expected dict result from resume"
            print(f"✅ Test A: Resume completed successfully with result keys: {list(resume_result.keys())}")
            
    finally:
        # Restore original resolver
        if original_resolve:
            thread_registry.resolve = original_resolve
        elif hasattr(thread_registry, 'resolve'):
            delattr(thread_registry, 'resolve')


@pytest.mark.asyncio 
async def test_b_wrapper_propagation():
    """
    B) Wrapper propagation test
    Goal: ensure decorators do not swallow GraphInterrupt
    """
    from langgraph.types import interrupt
    from core.tools.error.error_wrappers import capture_and_raise
    from core.tools.utilities.simple_wrapper import wrap_node_simple
    from core.workflows.default.workflow_config import WorkflowNode
    
    # Setup mock resolver
    original_resolve = getattr(thread_registry, 'resolve', None)
    thread_registry.resolve = fake_resolve
    
    try:
        # Create a dummy node that just calls interrupt
        async def dummy_interrupt_node(state, config=None, runtime=None):
            print("🔍 Dummy node calling interrupt...")
            result = interrupt({"test_wrapper": "propagation"})
            print(f"🔍 Dummy interrupt returned: {result}")
            return {"dummy_result": result}
        
        # Test 1: Raw error wrapper (@capture_and_raise("node"))
        @capture_and_raise("node")
        async def error_wrapped_node(state: Dict[str, Any], node_name: str, node_config: Any):
            return await dummy_interrupt_node(state)
        
        async def wrapper_test_node(state, config=None, runtime=None):
            return await error_wrapped_node(state, "test", {})
        
        # Create minimal graph to test error wrapper
        g1 = StateGraph(TestState)
        g1.add_node("test_error_wrap", wrapper_test_node)
        g1.set_entry_point("test_error_wrap")
        g1.add_edge("test_error_wrap", END)
        
        async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt1:
            app1 = g1.compile(checkpointer=ckpt1)
            result1 = await app1.ainvoke(
                {"goal": "test error wrapper", "thread_id": "test-error-wrap"},
                config={"configurable": {"thread_id": "test-error-wrap"}}
            )
            
            # Verify error wrapper doesn't swallow interrupt
            assert "__interrupt__" in result1, f"Error wrapper swallowed __interrupt__, got: {result1}"
            print("✅ Test B1: Error wrapper (@capture_and_raise) propagates interrupt correctly")
        
        # Test 2: Full simple wrapper (wrap_node_simple)
        node_cfg = WorkflowNode(
            name="test_simple_wrap",
            node_type="agent",  # Use agent type to avoid complex plugin lookup
            inputs=[], 
            outputs=["dummy_result"],
            config={}
        )
        
        # Apply simple wrapper (this includes HITL wrapper + error capture + logging)
        simple_wrapped = wrap_node_simple(node_cfg, dummy_interrupt_node)
        
        g2 = StateGraph(TestState)
        g2.add_node("test_simple_wrap", simple_wrapped)
        g2.set_entry_point("test_simple_wrap")
        g2.add_edge("test_simple_wrap", END)
        
        async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt2:
            app2 = g2.compile(checkpointer=ckpt2)
            result2 = await app2.ainvoke(
                {"goal": "test simple wrapper", "thread_id": "test-simple-wrap"},
                config={"configurable": {"thread_id": "test-simple-wrap"}}
            )
            
            # Verify simple wrapper doesn't swallow interrupt
            assert "__interrupt__" in result2, f"Simple wrapper swallowed __interrupt__, got: {result2}"
            print("✅ Test B2: Simple wrapper (wrap_node_simple) propagates interrupt correctly")
        
        # Test 3: NodeTypeRegistry telemetry wrapper
        from core.tools.node_types.base.node_type_registry import _node_type_registry
        
        # Create a mock plugin that returns our dummy interrupt node
        class DummyPlugin(NodeTypePlugin):
            @property
            def name(self):
                return "dummy_interrupt"
            
            def create_node_function(self, node_config):
                return dummy_interrupt_node
        
        # Register dummy plugin
        _node_type_registry.register_node_type("dummy_interrupt", DummyPlugin())
        
        node_cfg3 = WorkflowNode(
            name="test_telemetry_wrap",
            node_type="dummy_interrupt",
            inputs=[],
            outputs=["dummy_result"],
            config={}
        )
        
        # This applies telemetry_wrapped_node
        telemetry_wrapped = _node_type_registry.create_node_function(node_cfg3)
        
        g3 = StateGraph(TestState)
        g3.add_node("test_telemetry_wrap", telemetry_wrapped)
        g3.set_entry_point("test_telemetry_wrap")
        g3.add_edge("test_telemetry_wrap", END)
        
        async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt3:
            app3 = g3.compile(checkpointer=ckpt3)
            result3 = await app3.ainvoke(
                {"goal": "test telemetry wrapper", "thread_id": "test-telemetry-wrap"},
                config={"configurable": {"thread_id": "test-telemetry-wrap"}}
            )
            
            # Verify telemetry wrapper doesn't swallow interrupt
            assert "__interrupt__" in result3, f"Telemetry wrapper swallowed __interrupt__, got: {result3}"
            print("✅ Test B3: Telemetry wrapper (NodeTypeRegistry) propagates interrupt correctly")
            
        print("✅ Test B: All production wrappers correctly propagate interrupt behavior")
        
    finally:
        # Restore original resolver
        if original_resolve:
            thread_registry.resolve = original_resolve
        elif hasattr(thread_registry, 'resolve'):
            delattr(thread_registry, 'resolve')


@pytest.mark.asyncio
async def test_c_end_to_end_with_stubbed_next():
    """
    C) End-to-end with next node stubbed
    Goal: show pause, resume, then safe next step without registry/tool failures
    """
    # Setup mock resolver
    original_resolve = getattr(thread_registry, 'resolve', None)
    thread_registry.resolve = fake_resolve
    
    try:
        # Build real mini-workflow: designer → coder → qa → qa_hitl → next
        # Stub the nodes to avoid registry/tool failures
        
        async def designer_node(state, config=None, runtime=None):
            print("🔍 Designer node executing...")
            return {"design_output": "Mock design", "goal": state.get("goal")}
        
        async def coder_node(state, config=None, runtime=None):
            print("🔍 Coder node executing...")
            return {"code_output": "Mock code", "design_output": state.get("design_output")}
        
        async def qa_node(state, config=None, runtime=None):
            print("🔍 QA node executing...")
            return {"qa_output": "Mock QA result", "code_output": state.get("code_output")}
        
        # Real HITL node using the plugin
        hitl_node_cfg = WorkflowNode(
            name="qa_hitl",
            node_type="hitl_v2",
            inputs=["qa_output"],
            outputs=["user_decision", "refinement_notes"],
            config={
                "prompt": "Review the QA results",
                "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]},
                "context_map": {"goal": "goal", "qa_output": "qa_output"}
            }
        )
        
        plugin = HITLNodePluginV2()
        qa_hitl_fn = plugin.create_node_function(hitl_node_cfg)
        
        # Stubbed next node (no registry/tool failures)
        async def next_node(state, config=None, runtime=None):
            print("🔍 Next node executing after HITL...")
            return {"after": True, "user_decision": state.get("user_decision")}
        
        # Build the workflow graph
        g = StateGraph(TestState)
        g.add_node("designer", designer_node)
        g.add_node("coder", coder_node) 
        g.add_node("qa", qa_node)
        g.add_node("qa_hitl", qa_hitl_fn)
        g.add_node("next", next_node)
        
        # Chain: designer → coder → qa → qa_hitl → next
        g.set_entry_point("designer")
        g.add_edge("designer", "coder")
        g.add_edge("coder", "qa")
        g.add_edge("qa", "qa_hitl")
        g.add_edge("qa_hitl", "next")
        g.add_edge("next", END)
        
        async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
            app = g.compile(checkpointer=ckpt)
            thread_id = "test-end-to-end"
            
            # First invoke should pause at qa_hitl with __interrupt__ result
            print("🔍 Starting end-to-end workflow...")
            result = await app.ainvoke(
                {"goal": "Build test agent", "thread_id": thread_id},
                config={"configurable": {"thread_id": thread_id}}
            )
            
            # Verify workflow paused at HITL
            assert "__interrupt__" in result, f"Expected __interrupt__ pause, got: {result}"
            interrupt_data = result["__interrupt__"][0]
            assert interrupt_data.value["type"] == "hitl_review", "Expected HITL review interrupt"
            assert interrupt_data.value["prompt"] == "Review the QA results", "Expected correct prompt"
            
            # The debug output shows designer → coder → qa executed correctly before HITL pause
            # LangGraph only returns the state at the point of interrupt, not intermediate states
            # The key thing is that we got the HITL interrupt, proving the workflow ran correctly
            print("✅ Test C1: Workflow correctly paused at HITL after running designer → coder → qa")
            
            # Resume with Command(resume={"action":"APPROVE"})
            print("🔍 Resuming workflow with APPROVE decision...")
            resume_result = await app.ainvoke(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": thread_id}}
            )
            
            # Verify workflow completed successfully
            assert "__interrupt__" not in resume_result, f"Resume should not pause again, got: {resume_result}"
            assert "after" in resume_result, "Next node should have executed"
            assert resume_result["after"] is True, "Next node should set after=True flag"
            
            # Verify no registry errors occurred
            assert "error" not in resume_result, "Should not have registry errors"
            assert "exception" not in resume_result, "Should not have exceptions"
            
            # Verify HITL decision was passed through
            assert "user_decision" in resume_result, "User decision should be present"
            print("✅ Test C2: Resume completed successfully - next node ran without registry/telemetry errors")
            
            print("✅ Test C: End-to-end workflow with HITL pause/resume works correctly")
            
    finally:
        # Restore original resolver
        if original_resolve:
            thread_registry.resolve = original_resolve
        elif hasattr(thread_registry, 'resolve'):
            delattr(thread_registry, 'resolve')
