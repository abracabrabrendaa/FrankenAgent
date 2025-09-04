"""
Pydantic event models for unified logging system

Provides compile-time type safety for all event types with models generated
from the existing event schema. Eliminates hardcoded field access patterns.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

# Base event model with common fields
class BaseEvent(BaseModel):
    """Base event model with common fields for all events"""
    model_config = ConfigDict(extra="allow")  # Allow additional fields for backward compatibility
    
    event_type: str
    schema_version: str = Field(default="1.0")
    timestamp: datetime = Field(default_factory=lambda: datetime.now())
    
    def model_dump_json(self, **kwargs):
        """Custom JSON serialization with datetime handling"""
        # Convert datetime to ISO format for JSON serialization
        data = self.model_dump()
        if isinstance(data.get('timestamp'), datetime):
            data['timestamp'] = data['timestamp'].isoformat()
        return json.dumps(data, **kwargs)

# Core workflow events
class WorkflowStartEvent(BaseEvent):
    event_type: str = Field(default="workflow_start")
    workflow_name: str
    workflow_id: Optional[str] = None
    framework: Optional[str] = None
    ts: Optional[float] = None
    inputs: Dict[str, Any] = Field(default_factory=dict)
    goal: Optional[str] = None
    node_count: int = Field(default=0)
    kind: str = Field(default="default")

class WorkflowEndEvent(BaseEvent):
    event_type: str = Field(default="workflow_end")
    workflow_name: str
    workflow_id: Optional[str] = None
    framework: Optional[str] = None
    ts: Optional[float] = None
    success: bool = Field(default=True)
    final_state: Dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = Field(default=0)
    error: Optional[str] = None
    kind: str = Field(default="default")

class WorkflowPendingEvent(BaseEvent):
    event_type: str = Field(default="workflow_pending")
    workflow_name: str
    workflow_id: Optional[str] = None
    framework: Optional[str] = None
    ts: Optional[float] = None
    final_state: Dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = Field(default=0)
    kind: str = Field(default="default")

class WorkflowSummaryEvent(BaseEvent):
    event_type: str = Field(default="workflow_summary")
    # Required fields according to event_schema.json
    workflow_name: str
    total_events: int
    # Optional fields
    workflow_id: Optional[str] = None
    duration_ms: Optional[int] = None
    success: Optional[bool] = None
    summary: Optional[Dict[str, Any]] = None
    kind: str = Field(default="default")
    # Additional fields from SummarySink
    session_id: Optional[str] = None
    framework: Optional[str] = None
    agents: List[Dict[str, Any]] = Field(default_factory=list)  # List of agent objects with details
    turns: int = Field(default=0)
    agent_results: int = Field(default=0)
    llm_calls: int = Field(default=0)
    tokens: Dict[str, int] = Field(default_factory=dict)
    cost_estimate: float = Field(default=0.0)
    errors: List[str] = Field(default_factory=list)
    meta: Dict[str, Any] = Field(default_factory=dict)

class WorkflowCompletionEvent(BaseEvent):
    event_type: str = Field(default="workflow_completion")
    goal: str
    final_iteration: int
    max_iterations: int
    final_qa_verdict: str
    total_agents_generated: Optional[int] = None
    workflow_duration_ms: Optional[int] = None
    success: Optional[bool] = None
    kind: str = Field(default="default")

# Node events
class NodeStartEvent(BaseEvent):
    event_type: str = Field(default="node_start")
    node_name: str
    agent_name: Optional[str] = None
    inputs: Dict[str, Any] = Field(default_factory=dict)
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None

class NodeEndEvent(BaseEvent):
    event_type: str = Field(default="node_end")
    node_name: str
    agent_name: Optional[str] = None
    success: bool = Field(default=True)
    error: Optional[str] = None
    result: Dict[str, Any] = Field(default_factory=dict)
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None

class ToolExecutionEvent(BaseEvent):
    event_type: str = Field(default="tool_execution")
    node_name: str
    tool_name: str
    tool_path: str = Field(default="compiled")  # "compiled" or "legacy"
    success: bool = Field(default=True)
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None
    # Tool-specific metadata
    operation: Optional[str] = None
    input_count: Optional[int] = None
    output_count: Optional[int] = None
    execution_time_ms: Optional[int] = None

class ToolStartEvent(BaseEvent):
    event_type: str = Field(default="tool_start")
    tool_name: str
    node_name: Optional[str] = None
    operation: Optional[str] = None
    inputs: Dict[str, Any] = Field(default_factory=dict)
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None

class ToolEndEvent(BaseEvent):
    event_type: str = Field(default="tool_end")
    tool_name: str
    success: bool = Field(default=True)
    node_name: Optional[str] = None
    operation: Optional[str] = None
    outputs: Dict[str, Any] = Field(default_factory=dict)
    result: Dict[str, Any] = Field(default_factory=dict)  # Some tools emit 'result' instead of 'outputs'
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    duration_ms: Optional[int] = None  # Some tools emit 'duration_ms' instead
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None

class DecisionEvent(BaseEvent):
    event_type: str = Field(default="decision")
    node_name: str
    next: str  # Next action or node to execute
    reason: Optional[str] = None
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")
    origin: Optional[str] = None

class NodeProgressEvent(BaseEvent):
    event_type: str = Field(default="node_progress")
    node_name: str
    message: str
    kind: str = Field(default="default")

# Agent events
class AgentRunEvent(BaseEvent):
    event_type: str = Field(default="agent_run")
    agent_name: str
    success: bool = Field(default=True)
    task: Optional[str] = None
    output_preview: Optional[str] = None
    duration_ms: int = Field(default=0)
    error: Optional[str] = None
    tokens_prompt: int = Field(default=0)
    tokens_completion: int = Field(default=0)
    cost_estimate: float = Field(default=0.0)
    model: Optional[str] = None
    workflow_id: Optional[str] = None  # For LangGraph workflows
    session_id: Optional[str] = None   # For AutoGen collaborations
    kind: str = Field(default="default")

class AgentOutputEvent(BaseEvent):
    event_type: str = Field(default="agent_output")
    node_name: str
    agent_name: str
    output: Any = Field(..., description="Agent output (can be any type)")
    config: Dict[str, Any] = Field(default_factory=dict)
    workflow_id: Optional[str] = None
    kind: str = Field(default="default")

class AgentRefinementEvent(BaseEvent):
    event_type: str = Field(default="agent_refinement")
    agent_name: str
    iteration: int
    refinement_type: str
    qa_feedback: str
    original_output_length: Optional[int] = None
    refined_output_length: Optional[int] = None
    improvement_ratio: Optional[float] = None
    kind: str = Field(default="default")

# LLM events
class LLMResponseEvent(BaseEvent):
    event_type: str = Field(default="llm_response")
    agent_name: str
    model: str
    status: str
    framework: Optional[str] = None
    ts: Optional[float] = None
    prompt: Optional[str] = None
    output: Optional[str] = None
    tokens_prompt: int = Field(default=0)
    tokens_completion: int = Field(default=0)
    cost_estimate: float = Field(default=0.0)
    provider: Optional[str] = None
    latency_ms: Optional[int] = None
    error: Optional[str] = None
    estimated: Optional[bool] = Field(default=None)
    estimated_live_tokens: Optional[int] = Field(default=None)
    final_provider_tokens: Optional[int] = Field(default=None)
    workflow_id: Optional[str] = None
    session_id: Optional[str] = None
    kind: str = Field(default="default")

class AllocationEvent(BaseEvent):
    event_type: str = Field(default="allocation")
    model: str
    tokens_prompt_est: int
    max_context: int
    context_ratio: Optional[float] = None
    will_truncate: Optional[bool] = None
    kind: str = Field(default="default")

# HITL events
class HITLRequestEvent(BaseEvent):
    event_type: str = Field(default="hitl_request")
    request_id: str
    stage: str
    confidence_score: float
    content_summary: str
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class HITLResponseEvent(BaseEvent):
    event_type: str = Field(default="hitl_response")
    request_id: str
    decision: str
    feedback: Optional[str] = None
    response_time_ms: Optional[int] = None
    kind: str = Field(default="default")

class HITLPromptEvent(BaseEvent):
    event_type: str = Field(default="hitl_prompt")
    agent_name: str
    content_preview: str
    stage: Optional[str] = None
    request_id: Optional[str] = None
    confidence_score: Optional[float] = None
    content_summary: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class HITLDecisionEvent(BaseEvent):
    event_type: str = Field(default="hitl_decision")
    agent_name: str
    feedback_preview: str
    decision: Optional[str] = None
    request_id: Optional[str] = None
    feedback: Optional[str] = None
    response_time_ms: Optional[int] = None
    kind: str = Field(default="default")

class HITLMetricsEvent(BaseEvent):
    event_type: str = Field(default="hitl_metrics")
    agent_name: str
    metrics_data: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class HITLInterruptEvent(BaseEvent):
    event_type: str = Field(default="hitl_interrupt")
    thread_id: str
    workflow: str
    request: Dict[str, Any]
    kind: str = Field(default="default")

class HITLResumeEvent(BaseEvent):
    event_type: str = Field(default="hitl_resume")
    thread_id: str
    workflow: str
    resume_config: Dict[str, Any]
    kind: str = Field(default="default")

class HITLErrorEvent(BaseEvent):
    event_type: str = Field(default="hitl_error")
    error_kind: str
    message: str
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class HITLWarningEvent(BaseEvent):
    event_type: str = Field(default="hitl_warning")
    warning_kind: str
    message: str
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

# HITL audit events

# Collaboration events
class CollaborationStartEvent(BaseEvent):
    event_type: str = Field(default="collaboration_start")
    session_id: str
    framework: Optional[str] = None
    ts: Optional[float] = None
    pattern_type: Optional[str] = None
    chat_task: Optional[str] = None
    agents: List[str] = Field(default_factory=list)
    max_turns: Optional[int] = None
    session_name: Optional[str] = None
    kind: str = Field(default="default")

class AgentSelectedEvent(BaseEvent):
    event_type: str = Field(default="agent_selected")
    agent_name: str
    turn_number: int
    framework: Optional[str] = None
    ts: Optional[float] = None
    turn: Optional[int] = None
    session_id: Optional[str] = None
    pattern_type: Optional[str] = None
    kind: str = Field(default="default")

class AgentStartEvent(BaseEvent):
    event_type: str = Field(default="agent_start")
    agent_name: str
    framework: Optional[str] = None
    ts: Optional[float] = None
    turn: Optional[int] = None
    session_id: Optional[str] = None
    turn_number: Optional[int] = None
    kind: str = Field(default="default")

class AgentResultEvent(BaseEvent):
    event_type: str = Field(default="agent_result")
    agent_name: str
    result_preview: str
    framework: Optional[str] = None
    ts: Optional[float] = None
    turn: Optional[int] = None
    session_id: Optional[str] = None
    turn_number: Optional[int] = None
    kind: str = Field(default="default")

class AgentCompletionEvent(BaseEvent):
    event_type: str = Field(default="agent_completion")
    agent_name: str
    turn_number: int
    session_id: Optional[str] = None
    kind: str = Field(default="default")

class CollaborationCompletionEvent(BaseEvent):
    event_type: str = Field(default="collaboration_completion")
    session_id: str
    final_turn: int
    framework: Optional[str] = None
    ts: Optional[float] = None
    pattern_type: Optional[str] = None
    total_agents: Optional[int] = None
    session_name: Optional[str] = None
    kind: str = Field(default="default")

class CollaborationErrorEvent(BaseEvent):
    event_type: str = Field(default="collaboration_error")
    error: str
    session_id: Optional[str] = None
    turn_number: Optional[int] = None
    kind: str = Field(default="default")

class CollaborationPauseEvent(BaseEvent):
    event_type: str = Field(default="collaboration_pause")
    active_session: str
    kind: str = Field(default="default")

class CollaborationResumeEvent(BaseEvent):
    event_type: str = Field(default="collaboration_resume")
    session_id: str
    kind: str = Field(default="default")

# QA and refinement events
class RefinementCycleEvent(BaseEvent):
    event_type: str = Field(default="refinement_cycle")
    iteration: int
    max_iterations: int
    stage: str
    qa_verdict: str
    qa_reason: str
    refinement_target: str
    kind: str = Field(default="default")

class QAAnalysisEvent(BaseEvent):
    event_type: str = Field(default="qa_analysis")
    qa_verdict: str
    confidence: float
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    agent_spec_length: Optional[int] = None
    code_length: Optional[int] = None
    issue_count: Optional[int] = None
    suggestion_count: Optional[int] = None
    kind: str = Field(default="default")

# Lazy loading events
class LazyLoadEvent(BaseEvent):
    event_type: str = Field(default="lazy_load")
    component_name: str
    component_type: str
    load_time: int
    agent_name: str
    kind: str = Field(default="default")

class LazyCleanupEvent(BaseEvent):
    event_type: str = Field(default="lazy_cleanup")
    cleaned_components: List[str]
    agent_name: str
    kind: str = Field(default="default")

# Error events
class ErrorEvent(BaseEvent):
    event_type: str = Field(default="error")
    error_type: str
    error_message: str
    operation: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class ErrorCapturedEvent(BaseEvent):
    event_type: str = Field(default="error_captured")
    error_type: str
    error_message: str
    function_name: str
    agent_name: Optional[str] = None
    node_name: Optional[str] = None
    operation: Optional[str] = None
    workflow_name: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

class LangGraphInterruptEvent(BaseEvent):
    event_type: str = Field(default="lg_interrupt")
    lg_run_id: str
    node_name: str
    menu_options: Optional[List[str]] = None
    menu_descriptions: Optional[Dict[str, str]] = None
    raw: Optional[Dict[str, Any]] = None
    type: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")

# Debug event
class DebugEvent(BaseEvent):
    event_type: str = Field(default="debug")
    message: str
    category: str = Field(default="general")
    context: Dict[str, Any] = Field(default_factory=dict)
    
    # Common debug fields
    value: Optional[Any] = None
    path: Optional[str] = None
    output_name: Optional[str] = None
    node_name: Optional[str] = None
    expected_outputs: Optional[List[str]] = None
    available_in_result: Optional[List[str]] = None
    field_mapping: Optional[Dict[str, Any]] = None
    tool_field: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    origin: Optional[str] = None
    workflow: Optional[str] = None
    rules: Optional[int] = None
    attempt: Optional[int] = None
    meta_keys: Optional[List[str]] = None
    
    # Component and system fields
    component_name: Optional[str] = None
    component_type: Optional[str] = None
    load_time: Optional[float] = None
    cleaned_components: Optional[List[str]] = None
    probe_point: Optional[str] = None
    notes: Optional[str] = None
    environment: Optional[Dict[str, Any]] = None
    logger_state: Optional[Dict[str, Any]] = None
    sinks: Optional[List[str]] = None
    pid: Optional[int] = None
    audit_dir: Optional[str] = None
    store_type: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    # Debug events allow arbitrary additional fields for flexibility
    model_config = ConfigDict(extra="allow")

# System events
class SystemInitializationEvent(BaseEvent):
    event_type: str = Field(default="system_initialization")
    component: str
    status: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    kind: str = Field(default="default")
    message: Optional[str] = None
    audit_dir: Optional[str] = None
    store_type: Optional[str] = None


class SystemErrorEvent(BaseEvent):
    event_type: str = Field(default="system_error")
    error_type: str
    error_message: str
    component: Optional[str] = None
    operation: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    details: Dict[str, Any] = Field(default_factory=dict)

# State tracing events
class StateMutationEvent(BaseEvent):
    event_type: str = Field(default="state_mutation")
    lg_run_id: str
    op: str
    key: str
    state_version: int
    old_hash: Optional[str] = None
    new_hash: Optional[str] = None
    old_type: Optional[str] = None
    new_type: Optional[str] = None
    node_name: Optional[str] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

class StateDiffEvent(BaseEvent):
    event_type: str = Field(default="state_diff")
    lg_run_id: str
    keys_changed: str
    node_name: str
    state_version_before: Optional[int] = None
    state_version_after: Optional[int] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

class StateValidationEvent(BaseEvent):
    event_type: str = Field(default="state_validation")
    lg_run_id: str
    validation_passed: bool
    node_name: str
    validation_reasons: Optional[str] = None
    state_version: Optional[int] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

class CheckpointPutEvent(BaseEvent):
    event_type: str = Field(default="checkpoint_put")
    lg_run_id: str
    op: str
    key: str
    state_version: Optional[int] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

class CheckpointGetEvent(BaseEvent):
    event_type: str = Field(default="checkpoint_get")
    lg_run_id: str
    op: str
    key: str
    state_version: Optional[int] = None
    checkpoint_hit: Optional[bool] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

class CheckpointAgetTupleEvent(BaseEvent):
    event_type: str = Field(default="checkpoint_aget_tuple")
    lg_run_id: str
    op: str
    key: str
    state_version: Optional[int] = None
    checkpoint_hit: Optional[bool] = None
    workflow_id: Optional[str] = None
    thread_id: Optional[str] = None
    run_id: Optional[str] = None
    execution_id: Optional[str] = None

# Event model registry
EVENT_MODELS = {
    "workflow_start": WorkflowStartEvent,
    "workflow_end": WorkflowEndEvent,
    "workflow_pending": WorkflowPendingEvent,
    "workflow_summary": WorkflowSummaryEvent,
    "workflow_completion": WorkflowCompletionEvent,
    "node_start": NodeStartEvent,
    "node_end": NodeEndEvent,
    "node_progress": NodeProgressEvent,
    "agent_run": AgentRunEvent,
    "agent_output": AgentOutputEvent,
    "agent_refinement": AgentRefinementEvent,
    "llm_response": LLMResponseEvent,
    "allocation": AllocationEvent,
    "hitl_request": HITLRequestEvent,
    "hitl_response": HITLResponseEvent,
    "hitl_prompt": HITLPromptEvent,
    "hitl_decision": HITLDecisionEvent,
    "hitl_metrics": HITLMetricsEvent,
    "hitl_interrupt": HITLInterruptEvent,
    "hitl_resume": HITLResumeEvent,
    "hitl_error": HITLErrorEvent,
    "hitl_warning": HITLWarningEvent,
    "collaboration_start": CollaborationStartEvent,
    "agent_selected": AgentSelectedEvent,
    "agent_start": AgentStartEvent,
    "agent_result": AgentResultEvent,
    "agent_completion": AgentCompletionEvent,
    "collaboration_completion": CollaborationCompletionEvent,
    "collaboration_error": CollaborationErrorEvent,
    "collaboration_pause": CollaborationPauseEvent,
    "collaboration_resume": CollaborationResumeEvent,
    "refinement_cycle": RefinementCycleEvent,
    "qa_analysis": QAAnalysisEvent,
    "lazy_load": LazyLoadEvent,
    "lazy_cleanup": LazyCleanupEvent,
    "error": ErrorEvent,
    "error_captured": ErrorCapturedEvent,
    "lg_interrupt": LangGraphInterruptEvent,
    "debug": DebugEvent,
    "system_initialization": SystemInitializationEvent,
    "system_error": SystemErrorEvent,
    "state_mutation": StateMutationEvent,
    "state_diff": StateDiffEvent,
    "state_validation": StateValidationEvent,
    "checkpoint_put": CheckpointPutEvent,
    "checkpoint_get": CheckpointGetEvent,
    "checkpoint_aget_tuple": CheckpointAgetTupleEvent,
}

def get_event_model(event_type: str) -> type[BaseEvent]:
    """Get the Pydantic model for an event type"""
    return EVENT_MODELS.get(event_type, BaseEvent)

def create_event_model(event_type: str, **data) -> BaseEvent:
    """Create a Pydantic event model instance"""
    model_class = get_event_model(event_type)
    return model_class(event_type=event_type, **data)

# Smoke test
if __name__ == "__main__":
    print(f"Available event models: {list(EVENT_MODELS.keys())}")
    
    # Test model creation
    try:
        workflow_event = WorkflowStartEvent(workflow_name="test_workflow")
        print(f"✓ Created WorkflowStartEvent: {workflow_event.workflow_name}")
        
        agent_event = AgentRunEvent(agent_name="test_agent", success=True)
        print(f"✓ Created AgentRunEvent: {agent_event.agent_name}")
        
        # Test validation
        try:
            # Intentionally create invalid event to test validation
            invalid_event = WorkflowStartEvent()  # type: ignore
            print("✗ Should have failed validation")
        except Exception as e:
            print(f"✓ Validation caught error: {type(e).__name__}")
            
    except Exception as e:
        print(f"✗ Model creation failed: {e}") 