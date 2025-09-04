#!/usr/bin/env python3
from typing import Any, Dict, List
from langgraph.types import Command, Send
from langgraph.graph import END
import json

def _as_list(x): return x if isinstance(x, list) else []

def _flatten(state: Dict[str, Any]) -> Dict[str, Any]:
    flat: Dict[str, Any] = {}
    def _walk(obj: Any, prefix: str = ""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                key = f"{prefix}.{k}" if prefix else k
                if isinstance(v, (dict, list)):
                    _walk(v, key)
                else:
                    flat[k] = v  # leaf short key
                    flat[key] = v  # dotted path
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                key = f"{prefix}[{i}]" if prefix else f"[{i}]"
                if isinstance(v, (dict, list)):
                    _walk(v, key)
                else:
                    flat[key] = v
    _walk(state)
    return flat

def _render(value: Any, ctx: Dict[str, Any]) -> Any:
    flat = _flatten(ctx)
    if isinstance(value, str):
        out = value
        # simple mustache-like replacement; no eval
        for k, v in flat.items():
            ph = f"{{{{{k}}}}}"
            if ph in out:
                out = out.replace(ph, str(v))
        return out
    if isinstance(value, dict):
        return {k: _render(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [_render(v, ctx) for v in value]
    return value

def _dedup_key(tool: str, payload: Any) -> str:
    try:
        return f"{tool}:{json.dumps(payload, sort_keys=True, separators=(',',':'))}"
    except Exception:
        return f"{tool}:{str(payload)}"

async def tee_node(state: Dict[str, Any], cfg: Dict[str, Any] | None = None) -> Command:
    st = state if isinstance(state, dict) else {}
    rules = _as_list((cfg or {}).get("rules"))
    if not rules:
        return Command(goto=END)

    by_tool: Dict[str, List[Any]] = {}
    seen: set[str] = set()

    for i, rule in enumerate(rules):
        pred = rule.get("predicate")
        tool = rule.get("to")
        tmpl = rule.get("payload_template") or {}
        if not callable(pred) or not isinstance(tool, str) or not tool:
            continue
        try:
            if pred(st):
                payload = _render(tmpl, st)
                dk = _dedup_key(tool, payload)
                if dk in seen:
                    continue
                seen.add(dk)
                by_tool.setdefault(tool, []).append(payload)
        except Exception:
            # swallow effect errors; never break mainline
            continue

    if not by_tool:
        return Command(goto=END)

    sends: List[Send] = []
    for tool, payloads in by_tool.items():
        sends.append(Send(tool, payloads[0] if len(payloads) == 1 else payloads))
    return Command(goto=sends or END)

def is_tee_node(node_name: str) -> bool:
    return isinstance(node_name, str) and node_name.startswith("__tee__")
