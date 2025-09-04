#!/usr/bin/env python3
"""
Display Event Registry System
Provides extensible rendering for display events with complete field capture
"""

from typing import Dict, Any, Callable, Awaitable, Optional
from dataclasses import dataclass
from .render_payload import RenderPayload
import os
import random

# ============ Color and truncation helpers (configurable) ============

def _env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return str(v).lower() in ("1", "true", "yes", "on")

def _env_choice(name: str, choices: list[str], default: str) -> str:
    v = os.getenv(name, default)
    return v if v in choices else default

def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default

def _display_color_enabled() -> bool:
    # Force enable colors for now to debug
    return True  # _env_bool("DISPLAY_COLOR", True)

def _display_mode() -> str:
    return _env_choice("DISPLAY_MODE", ["minimal", "detailed"], "detailed")

def _display_max_len() -> int:
    return _env_int("DISPLAY_MAX_LEN", 300)

# Windows-compatible color codes
_COLOR = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "blue": "\033[94m",      # Bright blue for better visibility
    "green": "\033[92m",     # Bright green for better visibility
    "yellow": "\033[93m",    # Bright yellow for better visibility
    "red": "\033[91m",       # Bright red for better visibility
    "cyan": "\033[96m",      # Bright cyan for better visibility
    "magenta": "\033[95m",   # Bright magenta for better visibility
}

# Color rotation for agent output fields
_AGENT_OUTPUT_COLORS = ["blue", "green", "yellow", "cyan", "magenta"]
_color_index = 0

# Agent color mapping - each agent gets a consistent random color
_AGENT_COLORS = {}

def _get_agent_color(agent_name: str) -> str:
    """Get or assign a consistent random color for an agent"""
    if agent_name not in _AGENT_COLORS:
        # Assign a random color from the palette
        _AGENT_COLORS[agent_name] = random.choice(_AGENT_OUTPUT_COLORS)
    return _AGENT_COLORS[agent_name]

def _get_next_agent_color() -> str:
    """Get next color in rotation for agent output fields"""
    global _color_index
    color = _AGENT_OUTPUT_COLORS[_color_index % len(_AGENT_OUTPUT_COLORS)]
    _color_index += 1
    return color

def _colorize(text: str, color: str) -> str:
    # Always try to colorize for now to debug
    code = _COLOR.get(color)
    if code:
        return f"{code}{text}{_COLOR['reset']}"
    return text

def _truncate(text: str) -> str:
    if _display_mode() == "minimal":
        max_len = _display_max_len()
        return text if len(text) <= max_len else text[:max_len] + "..."
    return text

@dataclass
class RendererConfig:
    """Configuration for a renderer"""
    name: str
    description: str
    supported_formats: list[str]  # ["console", "json", "html", etc.]

class DisplayRegistry:
    """Registry for display event renderers"""
    
    def __init__(self):
        self._renderers: Dict[str, Dict[str, Callable]] = {}
        self._default_renderer: Optional[Callable] = None
        self._ordering: Dict[str, bool] = {}  # event_kind -> ordered flag
    
    def register_renderer(self, event_kind: str, renderer: Callable[[Dict[str, Any]], Awaitable[None]], 
                         config: Optional[RendererConfig] = None, *, ordered: bool = True):
        """Register a renderer for an event type"""
        if event_kind not in self._renderers:
            self._renderers[event_kind] = {}
        # Register as 'default' unless a specific name is provided
        renderer_name = config.name if config and config.name else "default"
        self._renderers[event_kind][renderer_name] = renderer
        self._ordering[event_kind] = ordered
    
    def get_renderer(self, event_kind: str, renderer_name: str = "default") -> Optional[Callable]:
        """Get a renderer for an event type"""
        if event_kind in self._renderers:
            return self._renderers[event_kind].get(renderer_name)
        return None
    
    def get_default_renderer(self) -> Optional[Callable]:
        """Get the default renderer for unknown events"""
        return self._default_renderer
    
    def set_default_renderer(self, renderer: Callable[[Dict[str, Any]], Awaitable[None]]):
        """Set the default renderer for unknown events"""
        self._default_renderer = renderer
    
    def get_ordering(self, event_kind: str) -> bool:
        """Get the ordering flag for an event type (defaults to True for safety)"""
        return self._ordering.get(event_kind, True)

# Global registry instance
_registry = DisplayRegistry()

def get_registry() -> DisplayRegistry:
    """Get the global display registry"""
    return _registry

def register_renderer(event_kind: str, renderer: Callable[[Dict[str, Any]], Awaitable[None]], 
                     config: Optional[RendererConfig] = None, *, ordered: bool = True):
    """Register a renderer for an event type"""
    _registry.register_renderer(event_kind, renderer, config, ordered=ordered)

def get_renderer(event_kind: str, renderer_name: str = "default") -> Optional[Callable]:
    """Get a renderer for an event type"""
    return _registry.get_renderer(event_kind, renderer_name)

def get_ordering(event_kind: str) -> bool:
    """Get the ordering flag for an event type"""
    return _registry.get_ordering(event_kind)

# ============================================================================
# Default Console Renderers - Complete Field Capture from Inventory
# ============================================================================

async def console_workflow_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for workflow_start events - ALL inventory fields"""
    workflow_name = payload.get('workflow_name', '?')
    goal = payload.get('goal', '?')
    node_count = payload.get('node_count', 0)
    description = payload.get('description', '?')
    version = payload.get('version', '?')
    
    print(f"🚀 WORKFLOW {workflow_name} START")
    print(f"📝 Description: {description}")
    print(f"📋 Version: {version}")
    print(f"📋 Goal: {goal}")
    print(f"🔗 Nodes: {node_count}")

async def console_workflow_end_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for workflow_end events - ALL inventory fields"""
    workflow_name = payload.get('workflow_name', '?')
    success = payload.get('success', False)
    duration_ms = payload.get('duration_ms', 0)
    error = payload.get('error')
    payload.get('final_state')
    
    # ✅ Include ALL inventory fields
    total_tokens = payload.get('total_tokens', 0)
    total_cost = payload.get('total_cost', 0.0)
    total_calls = payload.get('total_calls', 0)
    
    status = "✅" if success else "❌"
    print(f"{status} WORKFLOW {workflow_name} END ({duration_ms}ms)")
    
    # Display summary if available
    if total_tokens > 0:
        print("💰 WORKFLOW SUMMARY:")
        print(f"📊 Total Tokens: {total_tokens:,}")
        print(f"💰 Total Cost: ${total_cost:.6f}")
        print(f"🔄 Total Calls: {total_calls}")
    
    if error:
        print(f"❌ Error: {error}")

async def console_workflow_summary_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for workflow_summary events"""
    summary = payload.get('summary', {})
    
    # Display basic workflow summary
    workflow_name = summary.get("workflow_name", "unknown")
    total_errors = summary.get("total_errors", 0)
    duration_ms = payload.get("duration_ms", 0)
    
    # Use framework rules to determine which fields to display
    framework = payload.get("framework", "unknown")
    
    # Load framework rules to get the summary field mappings
    from core.tools.logging.utils.framework_rules import framework_rules
    framework_rules_config = framework_rules.load_rules(framework)
    summary_rules = framework_rules_config.get("summary_fields", {})
    
    # Find the first total field and determine event type
    total_events = 0
    successful_events = 0
    failed_events = 0
    event_type = "Events"
    
    for field_name, field_config in summary_rules.items():
        if field_name.startswith("total_"):
            total_events = summary.get(field_name, 0)
            # Extract the event type from the field name (e.g., "total_turns" -> "Turns")
            event_type = field_name.replace("total_", "").title()
            # Look for corresponding successful/failed fields
            successful_field = field_name.replace("total_", "successful_")
            failed_field = field_name.replace("total_", "failed_")
            successful_events = summary.get(successful_field, 0)
            failed_events = summary.get(failed_field, 0)
            break
    
    print(f"📊 WORKFLOW SUMMARY: {workflow_name}")
    print(f"⏱️  Duration: {duration_ms}ms")
    print(f"🔗 Total {event_type}: {total_events}")
    print(f"✅ Successful: {successful_events}")
    print(f"❌ Failed: {failed_events}")
    print(f"⚠️  Errors: {total_errors}")
    
    # Display token usage if available
    token_usage = summary.get("token_usage", {})
    if token_usage and token_usage.get("total_tokens", 0) > 0:
        total_tokens = token_usage.get("total_tokens", 0)
        total_cost = token_usage.get("total_cost", 0.0)
        print("\n💰 TOKEN USAGE SUMMARY:")
        print(f"📊 Total Tokens: {total_tokens:,}")
        print(f"💰 Total Cost: ${total_cost:.6f}")
        
        # Show breakdown by agent if available
        by_agent = token_usage.get("by_agent", {})
        if by_agent:
            print("\n🤖 BY AGENT:")
            for agent, data in sorted(by_agent.items(), key=lambda x: x[1]["cost"], reverse=True):
                tokens = data.get("tokens", 0)
                cost = data.get("cost", 0.0)
                runs = data.get("runs", 1)
                model = data.get("model", "unknown")  # Get the model field
                print(f"   {agent}:")
                print(f"     📝 Tokens: {tokens:,}")
                print(f"     💰 Cost: ${cost:.6f}")
                print(f"     🔄 Runs: {runs}")
                print(f"     🤖 Model: {model}")  # Display the model
        
        # Show breakdown by model if available
        by_model = token_usage.get("by_model", {})
        if by_model:
            print("\n🔧 BY MODEL:")
            for model, data in sorted(by_model.items(), key=lambda x: x[1]["cost"], reverse=True):
                tokens = data.get("tokens", 0)
                cost = data.get("cost", 0.0)
                runs = data.get("runs", 1)
                print(f"   {model}:")
                print(f"     📝 Tokens: {tokens:,}")
                print(f"     💰 Cost: ${cost:.6f}")
                print(f"     🔄 Runs: {runs}")

async def console_node_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for node_start events - ALL inventory fields"""
    node_name = payload.get('node_name', '?')
    agent_name = payload.get('agent_name')
    
    if agent_name:
        print(f"🔄 [{node_name}] ({agent_name}) Starting...")
    else:
        print(f"🔄 [{node_name}] Starting...")

async def console_node_end_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for node_end events - ALL inventory fields"""
    node_name = payload.get('node_name', '?')
    agent_name = payload.get('agent_name')
    success = payload.get('success', True)
    duration_ms = payload.get('duration_ms', 0)
    error = payload.get('error')
    
    status = "✅" if success else "❌"
    agent_info = f" ({agent_name})" if agent_name else ""
    timing = f" in {duration_ms}ms" if duration_ms > 0 else ""
    
    print(f"{status} [{node_name}]{agent_info} completed{timing}")
    if error:
        print(f"   ❌ Error: {error}")

async def console_agent_output_renderer(p: 'RenderPayload') -> None:
    """Console renderer for agent_output events - COMPLETELY DYNAMIC with colorization"""
    print(f"📤 [{p.node_name}] {p.agent_name} OUTPUT")
    
    for field, value in p.data.items():
        # Skip metadata fields if configured to hide
        if p.config and not getattr(p.config, 'show_agent_metadata', True) and field in ['tokens_prompt', 'tokens_completion', 'cost_estimate', 'model', 'provider']:
            continue
        
        # Smart formatting based on field name and content with colorization
        formatted_value = _format_field_for_display(field, value, p.agent_name)
        print(formatted_value)

def _format_field_for_display(field_name: str, value: Any, agent_name: str) -> str:
    """Smart formatting for different field types with agent-specific colors"""
    if isinstance(value, str):
        # Choose appropriate emoji based on field name
        emoji = _get_field_emoji(field_name)
        # Get agent's consistent color
        color = _get_agent_color(agent_name)
        field_text = f"{emoji} {field_name}: {value}"
        return _colorize(field_text, color)
    else:
        emoji = _get_field_emoji(field_name)
        # Get agent's consistent color
        color = _get_agent_color(agent_name)
        field_text = f"{emoji} {field_name}: {str(value)}"
        return _colorize(field_text, color)

def _get_field_emoji(field_name: str) -> str:
    """Get appropriate emoji for field type"""
    emoji_map = {
        'agent_spec': '📋',
        'code': '💻', 
        'verdict': '🎯',
        'reason': '📝',
        'issues': '⚠️',
        'suggestions': '💡',
        'feedback': '💬',
        'metadata': '📊',
        'artifacts': '📦',
        'output': '📤',
        'result': '✅'
    }
    return emoji_map.get(field_name, '📄')
    


async def console_hitl_request_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for hitl_request events - DISABLED to avoid duplicate display"""
    # DISABLED: CLI adapter already handles HITL display correctly
    # This was causing duplicate displays with hardcoded Y/N/E options
    pass

async def console_cli_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for cli_start events"""
    prompt = payload.get('prompt', '?')
    workflow = payload.get('workflow', '?')
    payload.get('display_mode', '?')
    print(f"🚀 Running {workflow} workflow with prompt: {prompt}...")

async def console_cli_error_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for cli_error events"""
    error = payload.get('error', '?')
    print(f"❌ Workflow failed: {error}")

async def console_debug_error_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for debug_error events - comprehensive error display"""
    error_type = payload.get('error_type', 'Unknown')
    error_message = payload.get('error_message', '?')
    agent_name = payload.get('agent_name', payload.get('node_name', 'unknown'))
    operation = payload.get('operation', 'unknown')
    stack_trace = payload.get('stack_trace', '')
    
    print("🔴 DEBUG ERROR CAPTURED")
    print("=" * 60)
    print(f"Agent/Node: {agent_name}")
    print(f"Operation: {operation}")
    print(f"Error Type: {error_type}")
    print(f"Message: {error_message}")
    
    if stack_trace:
        print("\nStack Trace:")
        print("-" * 40)
        lines = stack_trace.split('\n')[:5]
        for line in lines:
            if line.strip():
                print(f"  {line}")
        if len(stack_trace.split('\n')) > 5:
            print("  ... (truncated)")
    
    context = payload.get('context', {})
    if context:
        print(f"\nContext: {str(context)[:1000]}...")

async def console_default_renderer(payload: Dict[str, Any]) -> None:
    """Default console renderer for unknown events"""
    # Respect LOG_LEVEL for unknown events
    import os
    if os.getenv("LOG_LEVEL", "INFO").upper() == "DEBUG":
        kind = payload.get('kind', 'unknown')
        print(f"• {kind}: {payload}")

async def console_tool_execution_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for tool_execution events"""
    node_name = payload.get('node_name', '?')
    tool_name = payload.get('tool_name', '?')
    tool_path = payload.get('tool_path', 'unknown')
    success = payload.get('success', True)
    
    status_icon = "✅" if success else "❌"
    print(f"🔧 [{node_name}] {status_icon} Tool: {tool_name} ({tool_path})")

async def console_tool_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for tool_start events"""
    node_name = payload.get('node_name', 'Unknown')
    tool_name = payload.get('tool_name', '?')
    operation = payload.get('operation', 'unknown')
    payload.get('origin', 'unknown')
    
    node_prefix = f"[{node_name}] " if node_name != 'Unknown' else ""
    print(f"🔧 {node_prefix}▶️ Starting Tool: {tool_name}")
    if operation != "unknown":
        print(f"   ⚙️ Operation: {operation}")

async def console_tool_end_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for tool_end events"""
    node_name = payload.get('node_name', 'Unknown')
    tool_name = payload.get('tool_name', '?')
    success = payload.get('success', True)
    operation = payload.get('operation', 'unknown')
    execution_time_ms = payload.get('execution_time_ms') or payload.get('duration_ms')
    error = payload.get('error')
    payload.get('origin', 'unknown')
    
    status_icon = "✅" if success else "❌"
    node_prefix = f"[{node_name}] " if node_name != 'Unknown' else ""
    print(f"🔧 {node_prefix}{status_icon} Tool Complete: {tool_name}")
    if operation != "unknown":
        print(f"   ⚙️ Operation: {operation}")
    if execution_time_ms is not None:
        print(f"   ⏱️ Duration: {execution_time_ms}ms")
    if error:
        print(f"   ❌ Error: {error}")
    
    # Show tool output data for tool nodes (detected by presence of 'outputs' field)
    result = payload.get('result', {})
    if result and isinstance(result, dict) and 'outputs' in result:
        # This looks like a tool node result
        outputs = result.get('outputs', {})
        if outputs and isinstance(outputs, dict):
            for key, value in outputs.items():
                if isinstance(value, list):
                    print(f"   📊 {key}: {len(value)} items")
                    # Show first few items as preview
                    if value and len(value) > 0:
                        if isinstance(value[0], dict) and 'title' in value[0]:
                            # RSS entries - show first few titles
                            for i, item in enumerate(value[:3]):
                                title = item.get('title', 'No title')[:60]
                                print(f"     {i+1}. {title}...")
                            if len(value) > 3:
                                print(f"     ... and {len(value) - 3} more")
                        else:
                            print(f"     Preview: {str(value[:2])}...")
                elif isinstance(value, str) and len(value) > 100:
                    print(f"   📄 {key}: {value[:100]}...")
                else:
                    print(f"   📄 {key}: {value}")

async def console_decision_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for decision events"""
    node_name = payload.get('node_name', '?')
    next_action = payload.get('next', '?')
    reason = payload.get('reason', 'No reason provided')
    payload.get('origin', 'unknown')
    
    print(f"🔄 [{node_name}] Decision: {next_action}")
    print(f"   💭 Reason: {reason}")

# ============================================================================
# AutoGen Collaboration Console Renderers
# ============================================================================

async def console_collaboration_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_start events"""
    session_id = payload.get('session_id', '?')
    session_name = payload.get('session_name', '?')
    pattern_type = payload.get('pattern_type', '?')
    chat_task = payload.get('chat_task', '?')
    agents = payload.get('agents', [])
    max_turns = payload.get('max_turns', 0)
    
    print(_colorize("🤝 COLLABORATION START", "bold"))
    if session_name and session_name != session_id:
        print(f"{_colorize('🆔', 'blue')} Session: {_colorize(session_id, 'cyan')} ({_colorize(session_name, 'green')})")
    else:
        print(f"{_colorize('🆔', 'blue')} Session: {_colorize(session_id, 'cyan')}")
    print(f"{_colorize('🎭', 'magenta')} Pattern: {_colorize(pattern_type, 'yellow')}")
    print(f"{_colorize('💬', 'green')} Chat Task: {_colorize(chat_task, 'blue')}")
    print(f"{_colorize('👥', 'cyan')} Agents: {_colorize(', '.join(agents), 'yellow')}")
    print(f"{_colorize('🔄', 'magenta')} Max Turns: {_colorize(str(max_turns), 'green')}")

async def console_agent_selected_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for agent_selected events"""
    agent_name = payload.get('agent_name', '?')
    turn_number = payload.get('turn_number', 0)
    payload.get('session_id', '?')
    payload.get('pattern_type', '?')
    
    agent_color = _get_agent_color(agent_name)
    print(f"{_colorize('👤', agent_color)} Agent Selected: {_colorize(agent_name, agent_color)} (Turn {_colorize(str(turn_number), 'yellow')})")

async def console_agent_start_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for agent_start events"""
    agent_name = payload.get('agent_name', '?')
    payload.get('session_id', '?')
    turn_number = payload.get('turn_number', 0)
    
    agent_color = _get_agent_color(agent_name)
    print(f"{_colorize('🔄', agent_color)} {_colorize(agent_name, agent_color)} starting turn {_colorize(str(turn_number), 'yellow')}...")

async def console_agent_result_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for agent_result events"""
    agent_name = payload.get('agent_name', '?')
    result_preview = payload.get('result_preview', '?')
    payload.get('session_id', '?')
    payload.get('turn_number', 0)
    
    agent_color = _get_agent_color(agent_name)
    print(f"{_colorize('📤', agent_color)} {_colorize(agent_name, agent_color)} result: {_colorize(result_preview, 'blue')}")

async def console_agent_completion_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for agent_completion events"""
    agent_name = payload.get('agent_name', '?')
    turn_number = payload.get('turn_number', 0)
    payload.get('session_id', '?')
    
    agent_color = _get_agent_color(agent_name)
    print(f"{_colorize('✅', agent_color)} {_colorize(agent_name, agent_color)} completed turn {_colorize(str(turn_number), 'yellow')}")

async def console_collaboration_completion_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_completion events"""
    session_id = payload.get('session_id', '?')
    session_name = payload.get('session_name', '?')
    final_turn = payload.get('final_turn', 0)
    payload.get('pattern_type', '?')
    total_agents = payload.get('total_agents', 0)
    
    print(_colorize("🎉 COLLABORATION COMPLETED", "bold"))
    if session_name and session_name != session_id:
        print(f"{_colorize('🆔', 'blue')} Session: {_colorize(session_id, 'cyan')} ({_colorize(session_name, 'green')})")
    else:
        print(f"{_colorize('🆔', 'blue')} Session: {_colorize(session_id, 'cyan')}")
    print(f"{_colorize('🔄', 'magenta')} Final Turn: {_colorize(str(final_turn), 'yellow')}")
    print(f"{_colorize('👥', 'cyan')} Total Agents: {_colorize(str(total_agents), 'green')}")

async def console_collaboration_error_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_error events"""
    error = payload.get('error', '?')
    session_id = payload.get('session_id', '?')
    turn_number = payload.get('turn_number', 0)
    
    print(_colorize("❌ COLLABORATION ERROR", "bold"))
    print(f"{_colorize('🆔', 'red')} Session: {_colorize(session_id, 'cyan')}")
    print(f"{_colorize('🔄', 'red')} Turn: {_colorize(str(turn_number), 'yellow')}")
    print(f"{_colorize('💥', 'red')} Error: {_colorize(error, 'red')}")

async def console_collaboration_pause_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_pause events"""
    session_id = payload.get('session_id', '?')
    print(f"{_colorize('⏸️', 'yellow')} COLLABORATION PAUSED: {_colorize(session_id, 'cyan')}")

async def console_collaboration_resume_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_resume events"""
    session_id = payload.get('session_id', '?')
    print(f"{_colorize('▶️', 'green')} COLLABORATION RESUMED: {_colorize(session_id, 'cyan')}")

async def console_collaboration_reset_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for collaboration_reset events"""
    session_id = payload.get('session_id', '?')
    print(f"{_colorize('🔄', 'magenta')} COLLABORATION RESET: {_colorize(session_id, 'cyan')}")

# ============================================================================
# Environment Probe Console Renderer
# ============================================================================

async def console_env_probe_renderer(payload: Dict[str, Any]) -> None:
    """Console renderer for env_probe events - shows environment and logging state"""
    probe_point = payload.get('probe_point', '?')
    notes = payload.get('notes')
    
    print(f"🔍 ENVIRONMENT PROBE at {probe_point}")
    if notes:
        print(f"📝 Notes: {notes}")
    
    # Display environment variables if available
    environment = payload.get('environment')
    if environment:
        print("🌍 Environment Variables:")
        for key, value in environment.items():
            if value is not None:
                print(f"   {key}: {value}")
            else:
                print(f"   {key}: NOT SET")
    
    # Display logger state if available
    logger_state = payload.get('logger_state')
    if logger_state:
        print("📊 Logger State:")
        for key, value in logger_state.items():
            print(f"   {key}: {value}")
    
    # Display sink status if available
    sinks = payload.get('sinks')
    if sinks and 'attached' in sinks:
        attached = sinks['attached']
        print(f"🔌 Attached Sinks ({len(attached)}):")
        for i, sink in enumerate(attached):
            sink_class = sink.get('class', 'Unknown')
            wrapped_class = sink.get('wrapped_class')
            path = sink.get('path')
            
            if wrapped_class:
                print(f"   {i+1}. {sink_class} → {wrapped_class}")
            else:
                print(f"   {i+1}. {sink_class}")
            
            if path:
                print(f"      📁 Path: {path}")
            
            # Display circuit breaker health if available
            circuit_breaker = sink.get('circuit_breaker')
            if circuit_breaker:
                cb_status = "🔴 OPEN" if circuit_breaker.get('open') else "🟢 CLOSED"
                print(f"      ⚡ Circuit Breaker: {cb_status}")
                if circuit_breaker.get('failure_count'):
                    print(f"         💥 Failures: {circuit_breaker['failure_count']}")
                if circuit_breaker.get('last_error'):
                    print(f"         ❌ Last Error: {circuit_breaker['last_error']}")
                if circuit_breaker.get('last_trip_ts'):
                    print(f"         ⏰ Last Trip: {circuit_breaker['last_trip_ts']}")
    
    # Display process ID if available
    pid = payload.get('pid')
    if pid:
        print(f"🆔 Process ID: {pid}")
    
    print("---")

# ============================================================================
# Sync Console Renderers for Console/Testing Mode (Variant A)
# ============================================================================



# ============================================================================
# Auto-Registration of Default Renderers
# ============================================================================

def _register_default_renderers():
    """Register ALL inventory events with complete field sets"""
    # LangGraph workflow events (ordered)
    register_renderer("workflow_start", console_workflow_start_renderer, ordered=True)
    register_renderer("workflow_end", console_workflow_end_renderer, ordered=True)
    register_renderer("workflow_summary", console_workflow_summary_renderer, ordered=True)
    from .decorators import with_agent_mapping
    register_renderer("agent_output", with_agent_mapping(console_agent_output_renderer), ordered=True)
    register_renderer("node_start", console_node_start_renderer, ordered=True)
    register_renderer("node_end", console_node_end_renderer, ordered=True)
    register_renderer("cli_start", console_cli_start_renderer, ordered=True)
    register_renderer("cli_error", console_cli_error_renderer, ordered=True)
    register_renderer("hitl_request", console_hitl_request_renderer, ordered=True)
    
    # AutoGen collaboration events (ordered)
    register_renderer("collaboration_start", console_collaboration_start_renderer, ordered=True)
    register_renderer("agent_selected", console_agent_selected_renderer, ordered=True)
    register_renderer("agent_start", console_agent_start_renderer, ordered=True)
    register_renderer("agent_result", console_agent_result_renderer, ordered=True)
    register_renderer("agent_completion", console_agent_completion_renderer, ordered=True)
    register_renderer("collaboration_completion", console_collaboration_completion_renderer, ordered=True)
    register_renderer("collaboration_error", console_collaboration_error_renderer, ordered=True)
    register_renderer("collaboration_pause", console_collaboration_pause_renderer, ordered=True)
    register_renderer("collaboration_resume", console_collaboration_resume_renderer, ordered=True)
    
    # Register debug error renderer (ordered)
    register_renderer("debug_error", console_debug_error_renderer, ordered=True)
    
    # Register tool execution renderer (ordered)
    register_renderer("tool_execution", console_tool_execution_renderer, ordered=True)
    register_renderer("tool_start", console_tool_start_renderer, ordered=True)
    register_renderer("tool_end", console_tool_end_renderer, ordered=True)
    register_renderer("decision", console_decision_renderer, ordered=True)
    
    # Register env probe renderer (unordered - diagnostic)
    register_renderer("env_probe", console_env_probe_renderer, ordered=False)
    
    # Set default renderer for unknown events
    _registry.set_default_renderer(console_default_renderer)

# Auto-register defaults when module is imported
_register_default_renderers() 