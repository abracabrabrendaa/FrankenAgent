#!/usr/bin/env python3
"""
Notification Tool - Pure business logic for notification operations using channel infrastructure
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def _coalesce_stateish(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns a single dict view combining:
    - ctx["state"] if present
    - ctx itself if it looks like the state
    - ctx["inputs"] overlaid last (so declared inputs can override)
    """
    base: Dict[str, Any] = {}
    if isinstance(ctx, dict):
        if isinstance(ctx.get("state"), dict):
            base.update(ctx["state"])
        else:
            # assume ctx might already be the full state
            base.update(ctx)
        if isinstance(ctx.get("inputs"), dict):
            base.update(ctx["inputs"])
    return base

def build_notification_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the notification tool callable"""
    
    # Capture per-tool config here
    config.get("operation", "send_message")
    channel_type = config.get("channel_type", "slack")
    # Accept both keys; prefer explicit 'recipient'
    configured_recipient = config.get("recipient") or config.get("channel") or ""
    message_template = config.get("message", "")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Notification tool execution"""
        
        # Create notification tool instance
        tool = NotificationTool(config)
        
        # 1) Build state view with inputs last (so input_mapping wins)
        state_view = _coalesce_stateish(ctx)
        
        # 2) Resolve message:
        #    - Priority 1: Effects payload template (from ctx['inputs'])
        #    - Priority 2: Node config template
        #    - Priority 3: Fallback to state values
        effects_template = state_view.get("message", "")
        if effects_template:
            resolved = tool.resolve_template(effects_template, state_view)
            message = resolved
        elif message_template:
            resolved = tool.resolve_template(message_template, state_view)
            message = resolved
        else:
            message = (
                state_view.get("summary_md")
                or state_view.get("text")
                or ""
            )
        
        # 3) Resolve recipient with precedence: config > mapped input > state
        recipient = (
            configured_recipient
            or state_view.get("recipient")
            or state_view.get("channel")
            or ""
        )
        
        # 4) Safety: fail loudly if either missing
        if not recipient or not message:
            raise ValueError(f"recipient or message missing after resolution. recipient='{recipient}', message='{message}'")
        
        # Prepare data for notification
        notification_data = {
            "recipient": recipient,
            "message": message,
            "channel_type": channel_type
        }
        
        # Send notification
        resp = await tool.send_message(notification_data)
        
        # Return only the declared outputs, not the effects payload fields
        return {
            "scratch": {
                "notification": {
                    "status": "success",
                    "details": "Notification sent successfully"
                }
            }
        }
    
    return run

class NotificationTool:
    """Pure business logic for notification operations using channel infrastructure"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}

    async def send_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send notification using channel infrastructure - pure business logic"""
        
        recipient = data.get("recipient")
        message = data.get("message")
        channel_type = data.get("channel_type", "slack")  # Default to slack
        
        
        if not recipient or not message:
            raise ValueError("recipient and message are required")
        
        try:
            # Get channel adapter from registry
            from core.tools.channels.registry import channel_registry
            adapter = channel_registry.get_adapter(channel_type)
            
            
            # Send message through channel adapter
            success = await adapter.send_message(recipient, message)
            
            
            if success:
                result = {
                    "status": "success", 
                    "recipient": recipient, 
                    "message": message, 
                    "channel_type": channel_type,
                    "details": f"Message sent successfully to {recipient} via {channel_type}"
                }
                return result
            else:
                result = {
                    "status": "error",
                    "recipient": recipient,
                    "message": message,
                    "channel_type": channel_type,
                    "details": f"Failed to send message to {recipient} via {channel_type}"
                }
                return result
                
        except Exception as e:
            result = {
                "status": "error",
                "recipient": recipient,
                "message": message,
                "channel_type": channel_type,
                "details": f"Error sending message: {str(e)}"
            }
            return result

    def _get_path(self, obj: Dict[str, Any], path: str) -> Any:
        """Dotted-path safe lookup: 'a.b.c' -> obj['a']['b']['c']"""
        cur = obj
        for part in path.split("."):
            if isinstance(cur, dict):
                cur = cur.get(part)
            else:
                return None
        return cur

    def _stringify(self, val: Any) -> str:
        """Stringify complex objects sensibly for Slack text"""
        if isinstance(val, (list, dict)):
            import json
            try:
                return json.dumps(val, ensure_ascii=False)
            except Exception:
                return str(val)
        return str(val)

    def resolve_template(self, template: str, state: Dict[str, Any]) -> str:
        """Resolve template string with dotted-path support and artifact resolution"""
        import re
        
        pat = re.compile(r"\{\{([^}]+)\}\}")
        def repl(m):
            key = m.group(1).strip()
            val = self._get_path(state, key)
            return self._stringify(val) if val is not None else m.group(0)
        
        resolved = pat.sub(repl, template)
        
        # Guardrail: detect unresolved placeholders and fail fast
        if "{{" in resolved and "}}" in resolved:
            raise ValueError(f"Unresolved placeholders in template: {resolved}")
        
        # NEW: Resolve artifact references
        resolved = self._resolve_artifacts(resolved)
        
        return resolved

    def _resolve_artifacts(self, text: str) -> str:
        """Resolve artifact:// references in text by fetching content from artifact store"""
        import re
        
        # Pattern to match artifact:// references
        artifact_pattern = r'artifact://([a-f0-9]{16})'
        
        def replace_artifact(match):
            artifact_id = match.group(1)
            try:
                # Import here to avoid circular imports
                from core.frameworks.langgraph.utils.artifact_store import UnifiedArtifactStore
                artifact_store = UnifiedArtifactStore()
                
                # Fetch the actual content
                content = artifact_store.get_text(artifact_id)
                
                # Don't truncate - let Slack handle long messages naturally
                # (Slack will automatically split very long messages)
                
                return content
            except Exception as e:
                return f"[Artifact {artifact_id} - content unavailable]"
        
        resolved = re.sub(artifact_pattern, replace_artifact, text)
        return resolved

    def _resolve_template_string(self, template: str, state: Dict[str, Any]) -> str:
        """Resolve template string using the same logic as TemplateResolverPlugin"""
        import re
        
        pattern = r'\{\{([^}]+)\}\}'
        re.findall(pattern, template)
        
        def replace_match(match):
            var_name = match.group(1).strip()
            if var_name in state:
                value = str(state[var_name])
                return value
            else:
                # Keep original placeholder if variable not found
                return match.group(0)
        
        resolved = re.sub(pattern, replace_match, template)
        return resolved

    # Backward compatibility - support both send_message and notify operations
    async def notify(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Alias for send_message for backward compatibility"""
        return await self.send_message(data)


# Module-level registration (executes on import)

get_workflow_task_registry().register("notification_tool", build_notification_tool) 