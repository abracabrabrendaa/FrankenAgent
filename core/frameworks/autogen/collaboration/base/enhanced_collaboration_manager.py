#!/usr/bin/env python3
"""
Enhanced Collaboration Manager - Pure Orchestration

Pure orchestration manager for collaboration with message routing support.
"""

import asyncio
from typing import Dict, Any, List, Optional, Literal, TYPE_CHECKING
from dataclasses import dataclass
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
from core.frameworks.autogen.collaboration.base.streaming.agent_container import AgentResponse
from core.frameworks.autogen.collaboration.base.streaming.collaboration_communication_utils import CollaborationCommunicationUtils
from core.frameworks.autogen.collaboration.base.streaming.collaboration_session_utils import CollaborationSessionUtils
from core.frameworks.autogen.collaboration.base.streaming.collaboration_message_utils import CollaborationMessageUtils
from core.tools.logging.core.manager import get_logger
from core.frameworks.autogen.collaboration.exceptions import AgentError, StateError


# Type definitions for better static checking
SessionStatus = Literal["running", "completed", "terminated"]


if TYPE_CHECKING:
    from core.session.session_manager import SessionManager


class EnhancedCollaborationManager:
    """
    Enhanced Collaboration Manager - Pure Orchestration
    
    This implementation focuses purely on orchestration logic, delegating
    communication, session management, and message routing to utility modules.
    """
    
    def __init__(self, state: Dict[str, Any], sessions: Optional["SessionManager"] = None, chat_task: Optional[str] = None):
        """
        Initialize pure orchestration collaboration manager.
        
        Args:
            state: Workflow state dictionary containing collaboration state
            sessions: Optional SessionManager instance for state management
            chat_task: Optional chat task/goal for the collaboration
        """
        self.state = state
        self.collaboration_state = state.setdefault("_collaboration", {})
        self.chat_task = chat_task or state.get("user_request") or state.get("input") or "Complete the task"
        
        # Centralized session manager
        self.sessions: Optional["SessionManager"] = None
        try:
            if sessions is not None:
                self.sessions = sessions
            else:
                from core.session.session_manager import SessionManager
                self.sessions = SessionManager()
        except Exception:
            self.sessions = sessions
        
        # Communication infrastructure (managed by utilities)
        self.message_router = None
        self.agent_containers = {}
        self.streaming_manager = None
        
        get_logger().emit("debug", message="Initialized EnhancedCollaborationManager", category="enhanced_cm")
    
    async def setup_collaboration(self, config: Dict[str, Any]) -> None:
        """
        Setup collaboration infrastructure using utilities.
        
        Args:
            config: Collaboration configuration
        """
        get_logger().emit("debug", message="Setting up collaboration", category="enhanced_cm")
        # Preserve last config for selection utils (agent ordering)
        try:
            self._last_config = dict(config or {})
        except Exception:
            self._last_config = config
        
        # ✅ NEW: Handle lazy agent resolution
        workflow_agents = self.state.get("_workflow_agents", {})
        agent_resolver = self.state.get("_agent_resolver")
        
        if workflow_agents is None and agent_resolver:
            # Use lazy agent resolution
            get_logger().emit("debug", message="Using lazy agent resolution", category="enhanced_cm")
            try:
                # Resolve all agents that are needed for this collaboration
                agent_names = config.get("agents", [])
                workflow_agents = {}
                for agent_name in agent_names:
                    try:
                        agent = agent_resolver(agent_name)
                        workflow_agents[agent_name] = agent
                        get_logger().emit("debug", message=f"Resolved agent: {agent_name}", category="enhanced_cm")
                    except Exception as e:
                        get_logger().emit("debug", message=f"Failed to resolve agent {agent_name}: {e}", category="enhanced_cm")
                        raise
            except Exception as e:
                get_logger().emit("debug", message=f"Lazy agent resolution failed: {e}", category="enhanced_cm")
                raise RuntimeError(f"Failed to resolve agents for collaboration: {e}")
        
        # Setup complete collaboration infrastructure with streaming using utility
        self.agent_containers, self.message_router, self.streaming_manager = (
            CollaborationMessageUtils.setup_collaboration_with_streaming(workflow_agents)
        )

        # Attach sessions and defaults (single wiring helper)
        self._attach_sessions_and_defaults(config)
        
        # Setup response callbacks using utility
        CollaborationMessageUtils.setup_response_callbacks(self.agent_containers, self._handle_agent_response)
        
        CollaborationMessageUtils.setup_message_routing(self.message_router, self.agent_containers)
        
        # Initialize pending responses for async communication
        self._pending_responses = {}
        
        get_logger().emit("debug", message="Collaboration setup complete", category="enhanced_cm")

    def _attach_sessions_and_defaults(self, config: Dict[str, Any]) -> None:
        """Attach CM-owned sessions to ports/executors and sync default session id from config if provided."""
        try:
            if self.sessions is None:
                return
            # Optional session id seed from config
            session_seed = (config or {}).get("session_id")
            for _container in self.agent_containers.values():
                agent_obj = getattr(_container, "agent", None)
                if agent_obj is None:
                    continue
                # Port may expose direct sessions (rare)
                if hasattr(agent_obj, "sessions"):
                    agent_obj.sessions = self.sessions
                # Embedded executor memory should use CM sessions
                try:
                    exec_obj = getattr(agent_obj, "exec", None)
                    memory_obj = getattr(exec_obj, "memory", None)
                    if memory_obj is not None and hasattr(memory_obj, "sessions"):
                        memory_obj.sessions = self.sessions
                except Exception:
                    pass
                # Align default session id early when provided by config
                if session_seed and hasattr(agent_obj, "default_session_id"):
                    try:
                        setattr(agent_obj, "default_session_id", session_seed)
                    except Exception:
                        pass
        except Exception:
            pass

    @dataclass
    class StepHandle:
        stream_id: str
        task: asyncio.Task
        agent_name: str
        session_id: str

    async def begin_step(self, wf_state: Dict[str, Any], config: Dict[str, Any]) -> "EnhancedCollaborationManager.StepHandle":
        """
        Begin a collaboration step, create a stream, and dispatch the agent request.
        Returns a handle with stream_id and the running task.
        """
        if not self.streaming_manager:
            raise StateError("StreamingManager not initialized. Call setup_collaboration first.")

        # Get or create session
        session_id = CollaborationCommunicationUtils.get_or_create_session(config, self.sessions)

        # Activate containers for session and align port default session ids
        for container in self.agent_containers.values():
            container.activate(session_id)
            try:
                port_obj = getattr(container, "agent", None)
                if port_obj is not None and hasattr(port_obj, "default_session_id"):
                    setattr(port_obj, "default_session_id", session_id)
            except Exception:
                pass

        # On first turn, emit collaboration_start for display sink
        try:
            logger = get_logger()
            if self.sessions and self.sessions.get_total_turns(session_id) == 0:
                logger.emit(
                    "collaboration_start",
                    session_id=session_id,
                    session_name=config.get("session_name"),
                    pattern_type=config.get("pattern_type", "unknown"),
                    agents=list(self.agent_containers.keys()),
                    max_turns=config.get("max_turns", 0),
                    chat_task=self.chat_task,
                )
        except Exception:
            pass

        # Select agent
        pattern = CollaborationSessionUtils.get_or_create_pattern(config, session_id, self.sessions)
        agents = list(self.agent_containers.keys())
        if not agents:
            raise AgentError("No agents available for collaboration")
        selected_agent = await self._select_next_speaker(pattern, agents, session_id)

        # Prepare content
        agent_content = self._prepare_agent_content(wf_state, selected_agent, session_id)

        # Use stream_scope for this step
        step_id = f"turn-{self.sessions.get_total_turns(session_id) if self.sessions else 0}"
        from core.workflows.utils.ids import stream_scope, current_stream_id
        
        with stream_scope(step_id):
            stream_id = current_stream_id()
            if stream_id:
                await self.streaming_manager.new_stream(
                    session_id=session_id,
                    step_id=step_id,
                    agent_names=[selected_agent],
                    stream_id=stream_id,
                    cancel_token=None,
                )
            else:
                # Fallback if stream_scope fails
                stream_id = f"{session_id}:{step_id}"
                await self.streaming_manager.new_stream(
                    session_id=session_id,
                    step_id=step_id,
                    agent_names=[selected_agent],
                    stream_id=stream_id,
                    cancel_token=None,
                )

        # Dispatch request to selected agent, passing stream_id
        container = self.agent_containers[selected_agent]

        async def _run_agent_request() -> Dict[str, Any]:
            logger = get_logger()
            # Emit agent_selected and agent_start for display
            try:
                turn_number = self.sessions.get_turn(session_id, selected_agent) if self.sessions else 0
                logger.emit(
                    "agent_selected",
                    agent_name=selected_agent,
                    turn_number=turn_number,
                    session_id=session_id,
                    pattern_type=config.get("pattern_type", "unknown"),
                )
                logger.emit(
                    "agent_start",
                    agent_name=selected_agent,
                    session_id=session_id,
                    turn_number=turn_number,
                )
            except Exception:
                pass

            await container.request_response(agent_content, "system", stream_id=stream_id)
            responses = container.get_buffered_responses()
            if responses:
                response = responses[-1].message
            else:
                response = AgentMessage(
                    sender=selected_agent,
                    message_type=MessageType.RESPONSE,
                    content="No response received",
                    session_id=session_id,
                    turn_number=self.sessions.get_turn(session_id, selected_agent) if self.sessions else 0,
                )

            # Update session state
            CollaborationSessionUtils.update_session_state(
                self.sessions, session_id, selected_agent, str(response.content), str(response.content)
            )

            # Emit agent_result and agent_completion for display
            try:
                preview = str(response.content)
                logger.emit(
                    "agent_result",
                    agent_name=selected_agent,
                    result_preview=preview,
                    session_id=session_id,
                    turn_number=self.sessions.get_turn(session_id, selected_agent) if self.sessions else 0,
                )
                logger.emit(
                    "agent_completion",
                    agent_name=selected_agent,
                    session_id=session_id,
                    turn_number=self.sessions.get_turn(session_id, selected_agent) if self.sessions else 0,
                )
            except Exception:
                pass

            # Check if collaboration should terminate after this agent's turn
            if self._check_termination(response, config, session_id):
                get_logger().emit("debug", message="Collaboration terminating after agent turn", category="enhanced_cm")
                # Emit collaboration completion event
                try:
                    current_turns = self.sessions.get_total_turns(session_id) if self.sessions else 0
                    logger.emit(
                        "collaboration_completion",
                        session_id=session_id,
                        session_name=self._last_config.get("session_name"),
                        final_turn=current_turns,
                        pattern_type=config.get("pattern_type", "unknown"),
                        total_agents=len(config.get("agents", [])),
                    )
                except Exception:
                    pass
                
                # Update session status and end session
                await self._end_session(wf_state, session_id)

            # Merge result
            return CollaborationCommunicationUtils.merge_collaboration_result(
                response, wf_state, selected_agent, session_id, self.sessions
            )

        task = asyncio.create_task(_run_agent_request())
        return EnhancedCollaborationManager.StepHandle(
            stream_id=stream_id,
            task=task,
            agent_name=selected_agent,
            session_id=session_id,
        )
    
    async def run_collaboration_step(self, wf_state: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run one collaboration step by delegating to begin_step and awaiting completion.
        """
        get_logger().emit("debug", message="Running collaboration step", category="enhanced_cm")
        handle = await self.begin_step(wf_state, config)
        result = await handle.task
        # Optionally evaluate termination based on result content
        return result
    
    async def _select_next_speaker(self, pattern: Any, agents: List[str], session_id: str) -> str:
        """
        Select next speaker using pattern - PURE ORCHESTRATION.
        
        Args:
            pattern: Collaboration pattern instance
            agents: List of available agents
            session_id: Session identifier
            
        Returns:
            Selected agent name
        """
        if not agents:
            raise AgentError("No agents available for selection")
        
        # Prefer config-defined agent order if available (via utils)
        config = getattr(self, "_last_config", {}) if hasattr(self, "_last_config") else self.state.get("_config", {})
        agents = CollaborationSessionUtils.get_ordered_agents(config, self.agent_containers)
        
        # Use pattern to select next agent (async method returns tuple)
        try:
            selection_ctx = CollaborationSessionUtils.build_selection_ctx(self.sessions, session_id)
            selected_agent, updated_state = await pattern.next_agent(agents, selection_ctx)
            CollaborationSessionUtils.persist_pattern_state(self.sessions, session_id, updated_state)
        except Exception as e:
            get_logger().emit("debug", message=f"Pattern selection failed, using fallback: {e}", category="enhanced_cm")
            selected_agent = agents[0]
        
        if not selected_agent or selected_agent not in agents:
            # Fallback to first agent
            selected_agent = agents[0]
        
        get_logger().emit("debug", message=f"Selected agent: {selected_agent}", category="enhanced_cm", agent=selected_agent)
        return selected_agent
    
    def _prepare_agent_content(self, wf_state: Dict[str, Any], agent_name: str, session_id: str) -> str:
        """
        Use ContextAssembler for content preparation.
        
        Args:
            wf_state: Workflow state
            agent_name: Name of the agent
            session_id: Session identifier
            
        Returns:
            Content for the agent
        """
        
        # Get agent from container
        container = self.agent_containers.get(agent_name)
        if not container:
            return wf_state.get("user_request", "")

        # Use ContextAssembler
        if self.sessions is None:
            return wf_state.get("user_request", "")

        # Update collaboration context with user_request
        self.sessions.update_collaboration_context(session_id, {
            "user_request": wf_state.get("user_request", ""),
            "workflow_context": wf_state.get("workflow_context", {}),
            "iteration_count": wf_state.get("iteration_count", 0)
        })
        
        # Determine current turn content using session utils (first turn → goal; later → last other agent output)
        content = CollaborationSessionUtils.prepare_turn_input(
            self.sessions,
            session_id,
            agent_name,
            wf_state.get("user_request", ""),
        )
        
        return content
    
    def _check_termination(self, message: AgentMessage, config: Dict[str, Any], session_id: str) -> bool:
        """
        Check if collaboration should terminate - PURE ORCHESTRATION.
        
        Args:
            message: Last agent message
            config: Collaboration configuration
            session_id: Session identifier
            
        Returns:
            True if should terminate
        """
        # Check max turns
        max_turns = config.get("max_turns", 10)
        if self.sessions:
            current_turns = self.sessions.get_total_turns(session_id)
            if current_turns >= max_turns:
                get_logger().emit("debug", message=f"Terminating due to max turns: {current_turns}/{max_turns}", category="enhanced_cm")
                return True
        
        # Check termination message
        if message.message_type == MessageType.TERMINATE:
            get_logger().emit("debug", message="Terminating due to termination message", category="enhanced_cm")
            return True
        
        # Check content for termination keywords (config-driven)
        content = str(message.content).lower()
        try:
            cfg = getattr(self, "_last_config", {}) or {}
            termination_keywords = [kw.lower() for kw in (cfg.get("termination_keywords") or ["end", "stop", "terminate", "complete", "finished"])]
        except Exception:
            termination_keywords = ["end", "stop", "terminate", "complete", "finished"]
        if any(keyword in content for keyword in termination_keywords):
            get_logger().emit("debug", message="Terminating due to termination keywords", category="enhanced_cm")
            return True
        
        return False
    
    async def _end_session(self, wf_state: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """
        End collaboration session - PURE ORCHESTRATION.
        
        Args:
            wf_state: Workflow state
            session_id: Session identifier
            
        Returns:
            Final workflow state
        """
        get_logger().emit("debug", message=f"Ending session: {session_id}", category="enhanced_cm")
        
        # Update session status
        if self.sessions:
            self.sessions.update_meta(session_id, {"status": "completed"})
        
        # Deactivate containers
        CollaborationMessageUtils.deactivate_containers(self.agent_containers)
        
        # Return final state
        wf_state["_collaboration"]["status"] = "completed"
        return wf_state
    
    async def cleanup(self) -> None:
        """Cleanup collaboration resources."""
        get_logger().emit("debug", message="Cleaning up collaboration", category="enhanced_cm")
        
        # Deactivate containers
        CollaborationMessageUtils.deactivate_containers(self.agent_containers)
        
        # Clear pending responses
        if hasattr(self, '_pending_responses'):
            self._pending_responses.clear()
        
        get_logger().emit("debug", message="Collaboration cleanup complete", category="enhanced_cm")
    
    async def _handle_agent_response(self, response: "AgentResponse") -> None:
        """Handle response from agent container."""
        get_logger().emit("debug", message=f"Received response from {response.agent_name}", 
                 category="enhanced_cm", agent=response.agent_name)
        
        # Store response for retrieval
        if not hasattr(self, '_pending_responses'):
            self._pending_responses = {}
        self._pending_responses[response.agent_name] = response
    
    async def _wait_for_agent_response(self, agent_name: str, timeout: float = 30.0) -> Optional["AgentResponse"]:
        """Wait for response from specific agent."""
        start_time = asyncio.get_event_loop().time()
        
        while (asyncio.get_event_loop().time() - start_time) < timeout:
            if hasattr(self, '_pending_responses') and agent_name in self._pending_responses:
                response = self._pending_responses.pop(agent_name)
                return response
            await asyncio.sleep(0.1)
        
        return None 