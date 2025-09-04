from typing import Any, Mapping, Sequence

class CompactPolicy:
    def __init__(
        self,
        max_depth:int=2,
        max_items:int=20,
        max_str:int=500,
        allow_keys:tuple[str,...]=(),
        drop_keys:tuple[str,...]=("_workflow_agents","workflow_config","_display"),
    ):
        self.max_depth=max_depth
        self.max_items=max_items
        self.max_str=max_str
        self.allow_keys=allow_keys
        self.drop_keys=drop_keys

DEFAULT_POLICY = CompactPolicy()

# Special policy for agent output events - much higher limits to preserve full content
AGENT_OUTPUT_POLICY = CompactPolicy(
    max_depth=3,      # Allow deeper nesting for agent output
    max_items=50,     # Allow more items
    max_str=10000,    # Much higher string limit for agent responses
    allow_keys=("code", "output", "result", "result_preview"),  # Preserve these fields
    drop_keys=("_workflow_agents","workflow_config","_display")
)

def compact(obj: Any, depth: int, policy: CompactPolicy=DEFAULT_POLICY) -> Any:
    """Return a JSON-safe compact view. Never mutates input."""
    # Depth guard
    if depth <= 0:
        return _summ(obj)

    # Primitives
    if obj is None or isinstance(obj, (bool,int,float,str)):
        if isinstance(obj, str) and len(obj) > policy.max_str:
            return obj[:policy.max_str] + f"... <{len(obj)-policy.max_str} chars more>"
        return obj

    # Simple containers
    if isinstance(obj, Mapping):
        out = {}
        # Keep allowlisted keys even if they would otherwise be dropped
        for k,v in list(obj.items()):
            if k in policy.drop_keys and k not in policy.allow_keys:
                out[k] = "<dropped>"
            else:
                out[k] = compact(v, depth-1, policy)
            if len(out) >= policy.max_items:
                out["<…>"] = f"+{len(obj)-policy.max_items} more keys"
                break
        return out

    if isinstance(obj, (list, tuple)):
        items = [compact(v, depth-1, policy) for v in obj[:policy.max_items]]
        if len(obj) > policy.max_items:
            items.append(f"<… +{len(obj)-policy.max_items} more>")
        return items if isinstance(obj, list) else tuple(items)

    if isinstance(obj, set):
        lst = list(obj)
        return compact(lst, depth, policy)

    # Unknown objects → summary
    return _summ(obj)

def _summ(x: Any) -> str:
    try:
        t = type(x).__name__
        n = len(x) if hasattr(x, "__len__") else None
        suffix = f" len={n}" if n is not None else ""
        return f"<{t}{suffix}>"
    except Exception:
        return f"<{type(x).__name__}>"
