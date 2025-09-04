# core/tools/logging/serializers.py
from dataclasses import is_dataclass, asdict
from enum import Enum
from typing import Any

PRIMITIVES = (str, int, float, bool, type(None))

def _safe_repr(obj: Any) -> str:
    # single-line, bounded repr to avoid log explosions
    cls = obj.__class__.__name__
    rid = hex(id(obj))
    return f"<{cls} {rid}>"

def _as_mapping(obj: Any) -> dict | None:
    """Known object adapters live here. Extend narrowly to avoid scope creep."""
    # LangGraphPort adapter — only stable, non-recursive fields
    try:
        # We import inside to avoid heavy deps at import time
        from core.workflows.main.ports.langgraph_port import LangGraphPort  # type: ignore
        if isinstance(obj, LangGraphPort):
            # pick the few fields that are meaningful for logs
            return {
                "_kind": "LangGraphPort",
                "name": getattr(obj, "name", None),
                "graph_id": getattr(obj, "graph_id", None),
                "node_count": getattr(getattr(obj, "graph", None), "num_nodes", None),
            }
    except Exception:
        pass
    return None  # no mapping available

def to_json_safe(obj: Any, _seen: set[int] | None = None) -> Any:
    """Recursively convert to JSON-serializable structures.
    Contract: returns only {dict,list,str,int,float,bool,None}.
    """
    if isinstance(obj, PRIMITIVES):
        return obj

    oid = id(obj)
    if _seen is None:
        _seen = set()
    if oid in _seen:
        return _safe_repr(obj)
    _seen.add(oid)

    # Native containers
    if isinstance(obj, dict):
        return {str(k): to_json_safe(v, _seen) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_json_safe(v, _seen) for v in obj]

    # Dataclasses
    if is_dataclass(obj) and not isinstance(obj, type):
        try:
            return to_json_safe(asdict(obj), _seen)
        except Exception:
            return _safe_repr(obj)

    # Enums
    if isinstance(obj, Enum):
        return obj.value

    # Known object adapters
    mapped = _as_mapping(obj)
    if mapped is not None:
        return to_json_safe(mapped, _seen)

    # Objects that expose a log dict
    for attr in ("to_log_dict", "__json__", "model_dump", "dict"):
        fn = getattr(obj, attr, None)
        if callable(fn):
            try:
                return to_json_safe(fn(), _seen)
            except Exception:
                break

    # Fallback
    return _safe_repr(obj)
