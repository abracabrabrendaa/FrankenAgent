"""
State tracing for LangGraph workflows using unified logging system.

Provides deterministic, per-key state persistence and mutation tracking
with minimal infrastructure overhead.
"""

from __future__ import annotations
from collections.abc import MutableMapping, Mapping
from typing import Any, Iterator, Callable, Optional, Dict
import copy, hashlib, json, time, os, asyncio

from core.tools.logging.core.manager import get_logger

_TRACER = None  # No longer needed - using unified logging

# Optional key filtering for targeted tracing
TARGET = set([k.strip() for k in os.getenv("TRACE_KEY_ONLY","").split(",") if k.strip()])

def _canon(obj: Any) -> str:
    """Deterministic JSON (handles sets/tuples minimally)."""
    def _normalize(x):
        if isinstance(x, dict):
            return {k: _normalize(x[k]) for k in sorted(x)}
        if isinstance(x, (list, tuple, set)):
            return [_normalize(v) for v in list(x)]
        return x
    return json.dumps(_normalize(obj), ensure_ascii=False, separators=(",", ":"))

def _sha256(obj: Any) -> str:
    try:
        s = _canon(obj).encode("utf-8")
    except Exception:
        s = str(obj).encode("utf-8")
    return hashlib.sha256(s).hexdigest()[:12]  # short hash for logs

def _diff_shallow(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict:
    """Key-level shallow diff to keep cost low."""
    changes = {}
    before_keys = set(before.keys())
    after_keys = set(after.keys())
    for k in sorted(before_keys ^ after_keys):
        changes[k] = {"kind": "added" if k in after else "removed"}
    for k in sorted(before_keys & after_keys):
        if before[k] is after[k]:
            continue
        if _sha256(before[k]) != _sha256(after[k]):
            changes[k] = {
                "kind": "modified",
                "old_h": _sha256(before[k]),
                "new_h": _sha256(after[k]),
                "old_t": type(before[k]).__name__,
                "new_t": type(after[k]).__name__,
            }
    return changes

class TracedState(MutableMapping[str, Any]):
    """
    A minimal proxy around the LangGraph state dict.
    Logs per-key mutations and tracks a monotonically increasing state_version.
    
    This class is designed to work with LangGraph's automatic state merging system.
    When LangGraph merges node outputs, it will call __setitem__ for each key,
    which automatically triggers our mutation logging.
    """
    __slots__ = ("_d", "_run_id", "_version", "_current_node")

    def __init__(self, backing: Optional[dict] = None, run_id: Optional[str] = None):
        self._d = dict(backing or {})
        # Require run_id to be provided - no fallback generation
        if not run_id:
            raise ValueError("run_id is required for TracedState - must be provided by workflow system")
        self._run_id = run_id
        self._version = 0
        self._current_node = ""

    # --- Mapping API ---
    def __getitem__(self, key: str) -> Any: return self._d[key]
    def __iter__(self) -> Iterator[str]: return iter(self._d)
    def __len__(self) -> int: return len(self._d)

    def __setitem__(self, key: str, value: Any) -> None:
        old = self._d.get(key, None)
        self._d[key] = value
        self._version += 1
        # Log after increment so version reflects the current state
        self._emit_mutation("set", key, old, value)

    def __delitem__(self, key: str) -> None:
        old = self._d[key]
        del self._d[key]
        self._version += 1
        # Log after increment so version reflects the current state
        self._emit_mutation("del", key, old, None)

    # --- Utilities ---
    @property
    def version(self) -> int: return self._version
    @property
    def run_id(self) -> str: return self._run_id

    def snapshot(self) -> dict:
        """Cheap deep copy for before/after diffs at node boundaries."""
        return copy.deepcopy(self._d)
        
    def set_current_node(self, node_name: str) -> None:
        """Set the current node name for tracing context."""
        self._current_node = node_name
    
    def update_from_node_output(self, node_output: Dict[str, Any]) -> None:
        """
        Handle bulk updates from LangGraph's automatic state merging.
        This method is called when a node returns a dict that LangGraph merges.
        """
        if not node_output:
            return
            
        # Log each key change as a mutation
        for key, value in node_output.items():
            old_value = self._d.get(key)
            self._d[key] = value
            self._version += 1
            # Log after increment so version reflects the current state
            self._emit_mutation("set", key, old_value, value)
    
    def update(self, other=None, **kwargs) -> None:
        """Handle updates from dict.update() calls."""
        if other:
            self.update_from_node_output(dict(other))
        if kwargs:
            self.update_from_node_output(kwargs)

    def _emit_mutation(self, op: str, key: str, old: Any, new: Any) -> None:
        """Emit state mutation event via unified logging system."""
        # Guard emission behind the feature flag
        if os.getenv("ENABLE_STATE_TRACE","false").lower() != "true":
            return
            
        # Hard filter: do not emit if key filtering is enabled and key not in target
        if TARGET and key not in TARGET:
            return
            
        logger = get_logger()
        logger.emit("state_mutation", 
            lg_run_id=self._run_id,
            node_name=self._current_node,  # add node name to show who touched the key
            op=op,
            key=key,
            state_version=self._version,
            old_hash=_sha256(old) if old is not None else "",
            new_hash=_sha256(new) if new is not None else "",
            old_type=type(old).__name__ if old is not None else "",
            new_type=type(new).__name__ if new is not None else "",
        )
        
        # The dedicated StateTraceSink will handle writing to trace files
        # No need for direct file writing here

def trace_node(node_name: str, validate: Optional[Callable[[dict], tuple[bool, list[str]]]] = None):
    """
    Decorator for LangGraph node functions of shape: (state: dict) -> dict
    - Emits before/after diff
    - Runs optional validation on the resulting state (for (c))
    """
    def _decorator(fn: Callable):
        def _wrapped(state, *args, **kwargs):
            # ensure TracedState wrapper
            traced_state: TracedState
            if not isinstance(state, TracedState):
                # Get run_id from state if available, otherwise require it to be passed
                run_id = getattr(state, "run_id", None) if hasattr(state, "run_id") else None
                if not run_id:
                    raise ValueError(f"run_id is required for tracing - state must have run_id attribute or be passed explicitly")
                traced_state = TracedState(state, run_id=run_id)
            else:
                traced_state = state
            
            # Set current node name for tracing context
            traced_state.set_current_node(node_name)
            
            before = traced_state.snapshot()
            before_version = traced_state.version
            
            # Execute the node function - pass TracedState directly to allow in-place mutation
            out = fn(traced_state, *args, **kwargs)
            
            # If node returned a new mapping, merge into proxy to keep tracking unified
            if out is not None and out is not traced_state:
                traced_state.update_from_node_output(dict(out))
            
            after = traced_state.snapshot()
            after_version = traced_state.version
            
            # Emit state diff event
            diff = _diff_shallow(before, after)
            # When key filtering is enabled, limit diffs to those keys
            if TARGET:
                diff = {k: v for k, v in diff.items() if k in TARGET}
            if diff:
                logger = get_logger()
                logger.emit("state_diff",
                    lg_run_id=traced_state.run_id,
                    node_name=node_name,
                    keys_changed=",".join(diff.keys()),
                    state_version_before=before_version,
                    state_version_after=after_version,
                )
            
            # Optional validation on specific keys
            if validate:
                ok, reasons = validate(after)
                logger = get_logger()
                logger.emit("state_validation",
                    lg_run_id=traced_state.run_id,
                    validation_passed=bool(ok),
                    node_name=node_name,
                    validation_reasons=";".join(reasons[:5]) if not ok else None,
                    state_version=after_version,
                )
            
            # Return the traced state to maintain tracing across nodes
            return traced_state
        return _wrapped
    return _decorator

# Custom state class for LangGraph that maintains tracing during automatic merging
class TracedLangGraphState:
    """
    A state class that LangGraph can use for automatic state merging while maintaining tracing.
    
    This class implements the necessary methods for LangGraph to merge node outputs
    while ensuring all state changes go through our TracedState proxy.
    """
    
    def __init__(self, traced_state: TracedState):
        self._traced_state = traced_state
    
    def __getitem__(self, key: str) -> Any:
        return self._traced_state[key]
    
    def __setitem__(self, key: str, value: Any) -> None:
        self._traced_state[key] = value
    
    def __contains__(self, key: str) -> bool:
        return key in self._traced_state
    
    def get(self, key: str, default: Any = None) -> Any:
        return self._traced_state.get(key, default)
    
    def keys(self):
        return self._traced_state.keys()
    
    def values(self):
        return self._traced_state.values()
    
    def items(self):
        return self._traced_state.items()
    
    def __iter__(self):
        return iter(self._traced_state)
    
    def __len__(self) -> int:
        return len(self._traced_state)
    
    def copy(self) -> Dict[str, Any]:
        """Return a copy of the underlying state for LangGraph's internal use."""
        return dict(self._traced_state)
    
    def update(self, other: Dict[str, Any]) -> None:
        """Handle bulk updates from LangGraph's state merging."""
        self._traced_state.update_from_node_output(other)

# Optional: wrap a checkpointer to confirm persistence
class CheckpointerProxy:
    def __init__(self, delegate, run_id_getter: Callable[[], str]):
        self._d = delegate
        self._rid = run_id_getter

    def __getattr__(self, name: str) -> Any:
        return getattr(self._d, name)

    # sync operations
    def put(self, *args, **kwargs):
        if hasattr(self._d, "put") and not asyncio.iscoroutinefunction(self._d.put):
            logger = get_logger()
            logger.emit("checkpoint_put",
                lg_run_id=self._rid(),
                op="put",
                key="checkpoint",
                state_version=0,  # Checkpoint operations don't have state version
            )
            return self._d.put(*args, **kwargs)
        raise AttributeError("put not available (sync)")

    def get(self, *args, **kwargs):
        if hasattr(self._d, "get") and not asyncio.iscoroutinefunction(self._d.get):
            logger = get_logger()
            res = self._d.get(*args, **kwargs)
            logger.emit("checkpoint_get",
                lg_run_id=self._rid(),
                op="get",
                key="checkpoint",
                state_version=0,
                checkpoint_hit=bool(res),
            )
            return res
        raise AttributeError("get not available (sync)")

    # async operations
    async def aput(self, *args, **kwargs):
        logger = get_logger()
        logger.emit("checkpoint_put",
            lg_run_id=self._rid(),
            op="aput",
            key="checkpoint",
            state_version=0,  # Checkpoint operations don't have state version
        )
        return await self._d.aput(*args, **kwargs)

    async def aget(self, *args, **kwargs):
        logger = get_logger()
        res = await self._d.aget(*args, **kwargs)
        logger.emit("checkpoint_get",
            lg_run_id=self._rid(),
            op="aget",
            key="checkpoint",
            state_version=0,
            checkpoint_hit=bool(res),
        )
        return res

    async def aget_tuple(self, *args, **kwargs):
        logger = get_logger()
        res = await self._d.aget_tuple(*args, **kwargs)
        logger.emit("checkpoint_aget_tuple",
            lg_run_id=self._rid(),
            op="aget_tuple",
            key="checkpoint",
            state_version=0,
            checkpoint_hit=bool(res),
        )
        return res


# Backward compatibility functions for simple_wrapper
def snapshot_state(state: Mapping[str, Any]) -> Dict[str, Any]:
    """Cheap deep copy for comparisons."""
    try:
        return copy.deepcopy(dict(state))
    except Exception:
        return dict(state)


def shallow_diff(before: Mapping[str, Any], after: Mapping[str, Any]) -> Dict[str, Dict[str, str]]:
    """Return a shallow key-level diff summary.
    
    Structure: { key: {"kind": "added|removed|modified", ... } }
    """
    return _diff_shallow(before, after)


def emit_mutations_from_updates(span, *, run_id: Optional[str], before: Mapping[str, Any], updates: Mapping[str, Any]) -> None:
    """Emit per-key mutation events based on an updates mapping."""
    if not os.environ.get("ENABLE_STATE_TRACE", "false").lower() == "true":
        return
    
    # Require run_id to be provided
    if not run_id:
        raise ValueError("run_id is required for emit_mutations_from_updates - must be provided by workflow system")
    
    logger = get_logger()
    for key, new_value in updates.items():
        old_value = before.get(key)
        logger.emit("state_mutation",
            lg_run_id=run_id,
            op="set",
            key=key,
            state_version=0,  # No version tracking in legacy mode
            old_hash=_sha256(old_value) if key in before else "",
            new_hash=_sha256(new_value),
            old_type=type(old_value).__name__ if key in before else "",
            new_type=type(new_value).__name__,
        )


