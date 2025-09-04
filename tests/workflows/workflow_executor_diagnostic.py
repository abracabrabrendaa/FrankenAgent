#!/usr/bin/env python3
"""
Workflow Executor - Core workflow execution logic
Separated from runner to keep it lean and focused
"""

import time
from typing import Dict, Any, Optional, AsyncGenerator

from core.workflows.default.simple_graph_builder_new import build_simple_graph
from core.tools.logging.core.manager import get_logger
from core.tools.logging.decorators import log_span
from core.tools.logging.debug import debug
from core.agents.updated_registry import get_registry
from core.tools.runtime.thread_registry import register_thread

# Add diagnostic probe import
from tests.diagnostics.env_probe import log_env_and_logging_snapshot

logger_instance = get_logger()


class WorkflowExecutor:
    """Core workflow execution logic - shared by different runners"""

    def __init__(self, config_loader):
        self.config_loader = config_loader
        self.plugins = []
        
        # Add diagnostic probe at initialization
        log_env_and_logging_snapshot("executor_init")
        
        # Add comprehensive logger status check
        print(f"🔍 EXECUTOR INIT - LOGGER STATUS:")
        print(f" Logger instance: {logger_instance}")
        print(f" Logger type: {type(logger_instance)}")
        print(f" Logger has config: {hasattr(logger_instance, 'config')}")
        print(f" Logger has sink_manager: {hasattr(logger_instance, 'sink_manager')}")
        
        if hasattr(logger_instance, 'config'):
            print(f" Logger config: {logger_instance.config}")
        
        if hasattr(logger_instance, 'sink_manager'):
            print(f" Sink manager type: {type(logger_instance.sink_manager)}")
            print(f" Sink count: {len(logger_instance.sink_manager.sinks)}")
            print(f" Sink types: {[type(sink).__name__ for sink in logger_instance.sink_manager.sinks]}")
            
            # Check each sink individually
            for i, sink in enumerate(logger_instance.sink_manager.sinks):
                print(f" Sink {i}: {type(sink).__name__}")
                enabled = getattr(sink, 'enabled', 'Unknown')
                print(f" Enabled: {enabled}")
                config = getattr(sink, 'config', 'No config')
                print(f" Config: {config}")
        
        # Check environment variables directly
        import os
        print(f" Environment variables:")
        print(f" LOG_LEVEL: {os.getenv('LOG_LEVEL', 'NOT SET')}")
        print(f" LOG_CONSOLE: {os.getenv('LOG_CONSOLE', 'NOT SET')}")
        print(f" LOG_FILE: {os.getenv('LOG_FILE', 'NOT SET')}")
        print(f" LOG_SCHEMA_VALIDATION: {os.getenv('LOG_SCHEMA_VALIDATION', 'NOT SET')}")
        print(f" ENV_PROBE_DEBUG: {os.getenv('ENV_PROBE_DEBUG', 'NOT SET')}")
        
        # Test basic logging functionality
        try:
            logger_instance.emit("executor_init_test", message="Logger test from executor init")
            print(" ✅ Test logging emit successful")
        except Exception as e:
            print(f" ❌ Test logging emit failed: {e}")
            import traceback
            traceback.print_exc()

    @log_span("workflow_execution", "workflow_executor")
    async def execute_workflow(self, workflow_name: str, inputs: Dict[str, Any], goal: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Core workflow execution logic - shared by both streaming and non-streaming runners"""
        
        # Add diagnostic probe at workflow start
        log_env_and_logging_snapshot("workflow_execution_start")
        
        # Load workflow configuration
        config = self.config_loader.load_workflow(workflow_name)
        
        # Add diagnostic probe after config loading
        log_env_and_logging_snapshot("config_loaded")
        
        # Load agents for this workflow (works for both engines)
        agents = self._load_workflow_agents(config)  # Single loading point for both engines!
        
        # Add diagnostic probe after agent loading
        log_env_and_logging_snapshot("agents_loaded")
        
        # Engine switchboard - route to appropriate executor
        if config.engine == "autogen":
            log_env_and_logging_snapshot("autogen_workflow_start")
            async for state in self._execute_autogen_workflow(config, inputs, goal, agents):
                yield state
            return
        
        # LangGraph workflow (default)
        log_env_and_logging_snapshot("langgraph_workflow_start")
        
        
        # Add diagnostic probe after plugin setup
        log_env_and_logging_snapshot("plugins_setup")
        
        # Build graph
        graph = build_simple_graph(config)
        
        # Add diagnostic probe after graph building
        log_env_and_logging_snapshot("graph_built")
        
        # Prepare initial state with pre-loaded agents
        initial_state = {
            **inputs,
            "iteration_count": 0,
            "_plugins": self.plugins,
            "_workflow_agents": agents
        }
        
        # Set workflow context - preserve user_request, let workflow_context evolve through refinement
        if "user_request" in inputs:
            initial_state["user_request"] = inputs["user_request"]
        elif goal:
            initial_state["user_request"] = goal
        
        # Add workflow configuration
        if config.agents:
            initial_state["workflow_config"] = {"agents": config.agents}
        
        # Track timing
        start_time = time.time()
        state = None  # Initialize state variable
        

        
        # Register agents/plugins for this thread in the runtime registry
        thread_id = f"{workflow_name}-{int(start_time * 1000)}"
        initial_state["thread_id"] = thread_id
        register_thread(thread_id, agents, self.plugins)
        
        # Handle workflow start
        self._handle_workflow_start(workflow_name, config, inputs, goal)
        
        try:
            # Execute workflow (streaming)
            async for state in graph.astream(initial_state):
                yield state
            
            # Handle workflow end
            duration_ms = int((time.time() - start_time) * 1000)
            self._handle_workflow_end(workflow_name, state, duration_ms, success=True)
            
        except Exception as e:
            # Handle error
            duration_ms = int((time.time() - start_time) * 1000)
            self._handle_workflow_end(workflow_name, state, duration_ms, success=False, error=str(e))
            raise

    def _create_agent_with_services(self, agent_name: str, runtime_cfg: dict, config: dict, shared_session_manager=None) -> tuple[Any, dict]:
        """Create agent and services bundle - shared between autogen and langgraph"""
        registry = get_registry()
        
        # Create agent with identity only
        agent = registry.create_agent(agent_name, {})
        
        # Create services with resolved config
        from corev2.services import MemoryService, PromptService, InferenceService, TelemetryService
        from corev2.services.context_assembler_service import ContextAssemblerService
        from core.session.session_manager import SessionManager
        
        # Use shared SessionManager if provided, otherwise create new one
        session_manager = shared_session_manager or SessionManager()
        
        services = {
            "memory": MemoryService(session_manager),
            "prompt": PromptService(),
            "inference": InferenceService(defaults=runtime_cfg),
            "telemetry": TelemetryService()
        }
        
        # Create executor
        from corev2.executor.agent_executor import AgentExecutor
        executor = AgentExecutor(
            agent=agent,
            assembler=ContextAssemblerService(),
            inference=services["inference"],
            telemetry=services["telemetry"],
            memory=services["memory"],
            prompt=services["prompt"]
        )
        
        return executor, services

    def _load_workflow_agents(self, config) -> Dict[str, Any]:
        """
        Load only agents needed for a workflow.
        
        Args:
            config: WorkflowConfig with engine and agent specifications
            
        Returns:
            Dict of agent_name -> port_instance (with injected executor)
        """
        # Add diagnostic probe at agent loading start
        log_env_and_logging_snapshot("agent_loading_start")
        
        agents = {}
        registry = get_registry()
        
        if config.engine == "autogen":
            # Get mode from workflow config (defaults to "chat")
            mode = getattr(config, 'mode', 'chat')
            
            # Create services and executor for each agent (session will be owned by CollaborationManager)
            for agent_name in config.agents.keys():
                # Resolve runtime config using inheritance system
                from core.tools.node_types.agent_nodes.agent_config_parser import resolve_agent_runtime_config
                runtime_cfg = resolve_agent_runtime_config(agent_name, config.__dict__)
                
                # Create agent and services using unified method (temporary sessions; CM will inject the canonical one)
                executor, _ = self._create_agent_with_services(agent_name, runtime_cfg, config, None)
                
                # Create port with executor (session id will be set by CollaborationManager at runtime)
                from corev2.ports.autogen_port import AutoGenPort
                port = AutoGenPort(executor, mode=mode)
                agents[agent_name] = port
                
        else:
            # langgraph
            # Load from config.nodes
            for node in config.iter_nodes():
                if node.agent:
                    agent_name = node.agent.get("name", node.name)
                    
                    # ✅ Resolve runtime config using inheritance system
                    from core.tools.node_types.agent_nodes.agent_config_parser import resolve_agent_runtime_config
                    runtime_cfg = resolve_agent_runtime_config(agent_name, config.__dict__, node.__dict__)
                    
                    # ✅ Create agent and services using unified method
                    executor, _ = self._create_agent_with_services(agent_name, runtime_cfg, config)
                    
                    # ✅ Create langgraph port with executor
                    from corev2.ports.langgraph_port import LangGraphPort
                    port = LangGraphPort(executor)
                    agents[agent_name] = port
        
        # Add diagnostic probe after agent loading complete
        log_env_and_logging_snapshot("agent_loading_complete")
        
        return agents

    

    def _handle_workflow_start(self, workflow_name: str, config, inputs: Dict[str, Any], goal: Optional[str] = None) -> None:
        """Handle workflow start events"""
        # Add diagnostic probe before logging
        log_env_and_logging_snapshot("workflow_start_logging")
        
        # Add specific console logging diagnostics
        print(f"🔍 CONSOLE DIAGNOSTIC - workflow_start:")
        print(f" Logger instance: {logger_instance}")
        print(f" Logger has sink_manager: {hasattr(logger_instance, 'sink_manager')}")
        
        if hasattr(logger_instance, 'sink_manager'):
            print(f" Sink count: {len(logger_instance.sink_manager.sinks)}")
            print(f" Sink types: {[type(sink).__name__ for sink in logger_instance.sink_manager.sinks]}")
        
        # Check environment variables directly
        import os
        print(f" LOG_LEVEL: {os.getenv('LOG_LEVEL', 'NOT SET')}")
        print(f" LOG_CONSOLE: {os.getenv('LOG_CONSOLE', 'NOT SET')}")
        print(f" LOG_FILE: {os.getenv('LOG_FILE', 'NOT SET')}")
        
        try:
            # Direct logging call to unified logging system
            logger_instance.emit("workflow_start", 
                               workflow_name=workflow_name, 
                               goal=goal, 
                               node_count=len(config.nodes) if hasattr(config, 'nodes') and config.nodes else 0)
            print(" ✅ Logging emit successful")
        except Exception as e:
            print(f" ❌ Logging emit failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Add diagnostic probe after logging
        log_env_and_logging_snapshot("workflow_start_logged")
        
       
        

    def _handle_workflow_end(self, workflow_name: str, final_state: Optional[Dict[str, Any]], duration_ms: int, success: bool = True, error: Optional[str] = None) -> None:
        """Handle workflow end events"""
        # Add diagnostic probe before logging
        log_env_and_logging_snapshot("workflow_end_logging")
        
        # Add specific console logging diagnostics
        print(f"🔍 CONSOLE DIAGNOSTIC - workflow_end:")
        print(f" Logger instance: {logger_instance}")
        print(f" Logger has sink_manager: {hasattr(logger_instance, 'sink_manager')}")
        
        if hasattr(logger_instance, 'sink_manager'):
            print(f" Sink count: {len(logger_instance.sink_manager.sinks)}")
            print(f" Sink types: {[type(sink).__name__ for sink in logger_instance.sink_manager.sinks]}")
        
        try:
            # Direct logging call to unified logging system
            logger_instance.emit("workflow_end", 
                               workflow_name=workflow_name, 
                               success=success, 
                               duration_ms=duration_ms)
            print(" ✅ Logging emit successful")
        except Exception as e:
            print(f" ❌ Logging emit failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Add diagnostic probe after logging
        log_env_and_logging_snapshot("workflow_end_logged")
        
        if success:
            if final_state is not None:
                # Plugin lifecycle events removed
                pass
        else:
            error_context = {"workflow_name": workflow_name, "error": error, "state": final_state or {}}
            
            # Direct logging call for error
            try:
                logger_instance.emit("error", 
                                   node_name="workflow", 
                                   node_type="workflow", 
                                   error_message=error or "Unknown error")
                print(" ✅ Error logging emit successful")
            except Exception as e:
                print(f" ❌ Error logging emit failed: {e}")
                import traceback
                traceback.print_exc()
            
            # Plugin lifecycle events removed
        
        # Removed duplicate logger.emit - plugin system handles workflow_end events
        #summary sink needs to be implemented - confirm

    async def _execute_autogen_workflow(self, config, inputs: Dict[str, Any], goal: Optional[str] = None, agents: Optional[Dict[str, Any]] = None) -> AsyncGenerator[Any, None]:
        """Execute AutoGen workflow using existing collaboration system"""
        # Add diagnostic probe at AutoGen workflow start
        log_env_and_logging_snapshot("autogen_workflow_execution_start")
        
        try:
            # Import AutoGen components
            from core.collaboration.config import create_collaboration_config
            from core.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
            from core.autogen.runner import CMRunner
            
            # Add diagnostic probe after imports
            log_env_and_logging_snapshot("autogen_imports_successful")
            
        except ImportError as e:
            # Add diagnostic probe on import failure
            log_env_and_logging_snapshot("autogen_imports_failed")
            raise RuntimeError(f"AutoGen backend not installed: {e}")
        
        # Extract task from inputs
        task = inputs.get("task") or inputs.get("goal") or goal or "Complete the task"
        
        # Create a stable session id for the autogen conversation (hint to CM)
        stable_session_id = inputs.get("session_id") or f"autogen-{config.name}"

        # Create AutoGen collaboration config from WorkflowConfig with stable session
        autogen_config = create_collaboration_config(
            pattern_type=config.pattern,
            agents=list(config.agents.keys()) if config.agents else [],
            max_turns=config.max_iterations or 6,
            pattern_config=config.agents or {},  # Agent configs become pattern config
            session_id=stable_session_id,
            termination_keywords=["COMPLETE", "DONE", "FINISHED"]
        )
        
        # Add diagnostic probe after config creation
        log_env_and_logging_snapshot("autogen_config_created")
        
        # Create workflow state with pre-loaded agents
        workflow_state = {
            "input": task,
            "workflow_context": f"AutoGen {config.name} workflow",
            "user_request": task,
            "_collaboration": {},
            "_workflow_agents": agents  # Use passed agents instead of cache
        }
        
        # Create collaboration manager and runner (CollaborationManager owns session state)
        collaboration_manager = EnhancedCollaborationManager(workflow_state)
        runner = CMRunner(collaboration_manager, autogen_config)
        
        # Add diagnostic probe after runner creation
        log_env_and_logging_snapshot("autogen_runner_created")
        
        # Suppress generic workflow_start banner for AutoGen (collaboration_start renders instead)
        
        # Execute AutoGen workflow using streaming API
        start_time = time.time()
        
        # Display consumer removed - not needed for this diagnostic version
        
        # Add diagnostic probe before execution
        log_env_and_logging_snapshot("autogen_execution_start")
        
        try:
            # Stream deltas during execution
            final_result = None
            async for delta in runner.run_stream(task=task):
                # Track the final result for workflow completion
                from core.autogen.task import TaskResult
                if isinstance(delta, TaskResult):
                    final_result = delta
                yield delta
            
            # Add diagnostic probe after successful execution
            log_env_and_logging_snapshot("autogen_execution_successful")
            
            # Process final result (suppress generic workflow_end banner; collaboration events render)
            if final_result:
                last_response = "AutoGen collaboration completed"
                if final_result.messages:
                    last_message = final_result.messages[-1]
                    last_response = last_message.to_text() if hasattr(last_message, 'to_text') else str(last_message)
                
                final_state = {
                    "task": task,
                    "result": last_response,
                    "messages": [msg.to_text() if hasattr(msg, 'to_text') else str(msg) for msg in final_result.messages],
                    "stop_reason": final_result.stop_reason,
                    "workflow_context": f"AutoGen {config.name} workflow",
                    "user_request": task
                }
                
                # (No workflow_end emit here for AutoGen; display handled by collaboration events)
                yield final_state
                return
            
        except Exception as e:
            # Add diagnostic probe on execution failure
            log_env_and_logging_snapshot("autogen_execution_failed")
            
            # Handle error
            duration_ms = int((time.time() - start_time) * 1000)
            self._handle_workflow_end(config.name, None, duration_ms, success=False, error=str(e))
            raise
