from core.session.session_manager import SessionManager
from core.agents.core.services.context_builder import ContextBuilder
from core.tools.core.llm_switchboard import get_llm_switchboard
from typing import Dict, Any, List, Union, AsyncGenerator, Optional
from dataclasses import dataclass, field

@dataclass
class InferenceResponse:
    """Smart response object that acts like string but preserves metadata and telemetry separately"""
    content: str
    # metadata is safe, user-facing (model name, latency, etc.) if you want it
    metadata: Dict[str, Any] = field(default_factory=dict)
    # telemetry is internal-only, never serialized to agents or workflows
    telemetry: Dict[str, Any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        return self.content
    
    def __repr__(self) -> str:
        return f"InferenceResponse(content='{self.content[:50]}...', metadata_keys={list(self.metadata.keys())}, telemetry_keys={list(self.telemetry.keys())})"
    
    def to_user_payload(self) -> Dict[str, Any]:
        """What agents/ports/workflows see—no telemetry."""
        # If you want to *completely* hide metadata too, return only {"content": self.content}
        return {"content": self.content, **({"metadata": self.metadata} if self.metadata else {})}
    
    # String-like methods that parsing functions need
    def upper(self) -> str:
        return self.content.upper()
    
    def lower(self) -> str:
        return self.content.lower()
    
    def strip(self) -> str:
        return self.content.strip()
    
    def splitlines(self) -> List[str]:
        return self.content.splitlines()
    
    def split(self, sep=None, maxsplit=-1) -> List[str]:
        return self.content.split(sep, maxsplit)
    
    def replace(self, old: str, new: str, count: int = -1) -> str:
        return self.content.replace(old, new, count)
    
    def startswith(self, prefix) -> bool:
        return self.content.startswith(prefix)
    
    def endswith(self, suffix) -> bool:
        return self.content.endswith(suffix)
    
    def find(self, sub: str, start: int = 0, end: Optional[int] = None) -> int:
        if end is None:
            return self.content.find(sub, start)
        return self.content.find(sub, start)
    
    def __contains__(self, item) -> bool:
        return item in self.content
    
    def __len__(self) -> int:
        return len(self.content)
    
    def __getitem__(self, key):
        """Support both string-like (integer index) and dict-like (key) access"""
        # If key is an integer or slice, treat as string indexing
        if isinstance(key, (int, slice)):
            return self.content[key]
        # If key is a string, treat as dict-like access
        elif isinstance(key, str):
            if key == "content":
                return self.content
            elif key in self.metadata:
                return self.metadata[key]
            else:
                raise KeyError(f"'{key}' not found in content or metadata")
        else:
            raise TypeError(f"Invalid key type: {type(key)}")
    
    def __iter__(self):
        return iter(self.content)
    
    # Support dict-like access for metadata while acting like string
    def get(self, key, default=None):
        """Support .get() method for metadata access like a dict"""
        if key == "content":
            return self.content
        elif key in self.metadata:
            return self.metadata[key]
        elif key in ["tokens_prompt", "tokens_completion", "cost_estimate", "model", "provider", "agent"]:
            # Common LLM metadata fields - return from metadata dict
            return self.metadata.get(key, default)
        else:
            return default
    
    def keys(self):
        """Return available keys for dict-like iteration"""
        return ["content"] + list(self.metadata.keys())
    
    def items(self):
        """Support dict-like iteration"""
        yield ("content", self.content)
        for k, v in self.metadata.items():
            yield (k, v)
    
    # Delegate any other string methods to content
    def __getattr__(self, name):
        return getattr(self.content, name)

class MemoryService:
    def __init__(self, session_manager: SessionManager):
        self.sessions = session_manager
    
    def get_history(self, session_id: str, k: int) -> List[Union[Dict[str, str], str]]:
        if not session_id: return []
        shared = self.sessions.get_shared_history(session_id)  # List[Dict[str, str]]
        per_agent = self.sessions.get_agent_history(session_id, "user")  # List[str]
        return (shared + per_agent)[-k:]
    
    def append(self, session_id: str, role: str, content: str) -> None:
        if session_id:
            # Add to agent-specific history (existing functionality)
            self.sessions.add_agent_message(session_id, role, content)
            # ADD: Also add to shared conversation history for context injection
            self.sessions.add_shared(session_id, role, content, "assistant")

class PromptService:
    def build(self, *, core_prompt: str, ctx: dict) -> str:
        return ContextBuilder.inject_context(core_prompt, ctx)

class InferenceService:
    def __init__(self, defaults: Dict[str, Any] | None = None):
        self.switchboard = get_llm_switchboard()
        self.defaults = defaults or {}

    async def call(self, agent_name: str, content: str, operation: str, overrides: Dict[str, Any] | None = None, session_id: Optional[str] = None) -> Union[Dict[str, Any], AsyncGenerator[Dict[str, Any], None], InferenceResponse]:
        eff = {**self.defaults, **(overrides or {})}  # workflow overrides > global
        result = self.switchboard.call(agent_name, content, operation, overrides=eff, session_id=session_id)
        
        # For chat operations, return smart response object that acts like string but preserves metadata
        if operation == "chat" and isinstance(result, dict) and "content" in result:
            content_str = result["content"]
            
            # Keep only low-risk items in user-facing metadata (optional)
            safe_meta = {
                k: result[k] 
                for k in ("model", "provider") if k in result
            }
            
            telemetry = {
                # full fidelity; internal only
                "tokens_prompt": result.get("tokens_prompt", 0),
                "tokens_completion": result.get("tokens_completion", 0),
                "cost_estimate": result.get("cost_estimate", 0.0),
                "latency_ms": result.get("latency_ms"),
                "raw_model": result.get("model"),
                "raw_provider": result.get("provider"),
            }
            
            # InferenceResponse provides unified string+dict access for agents
            return InferenceResponse(content=content_str, metadata=safe_meta, telemetry=telemetry)
        
        # For other operations (stream, embed), return as-is
        return result

class TelemetryService:
    def emit(self, event: str, data: Dict[str, Any]) -> None:
        from core.tools.logging.utils.debug import debug
        debug.log(event, category="telemetry", **data)
