#!/usr/bin/env python3
from __future__ import annotations
from time import perf_counter
from typing import Any, AsyncGenerator, Dict, Optional
from core.tools.logging.core.manager import get_logger

def _get_text(ev: Any) -> Optional[str]:
    # keep conservative – we do NOT depend on any schema here
    if isinstance(ev, str):
        return ev
    return getattr(ev, "content", None) or getattr(getattr(ev, "delta", None), "content", None)

def _get_usage(ev: Any) -> Optional[Dict[str, Any]]:
    # Look for a special usage envelope (your streaming_router already sends one),
    # OR partial usage on ev.usage if the SDK exposes it mid-stream.
    if getattr(ev, "content", None) == "__USAGE_ENVELOPE__":
        meta = getattr(ev, "metadata", None) or {}
        # metadata sometimes carries strings – normalize safely
        def _num(x, castf, default):
            try: return castf(x)
            except Exception: return default
        return {
            "prompt_tokens": _num(meta.get("prompt_tokens"), int, 0),
            "completion_tokens": _num(meta.get("completion_tokens"), int, 0),
            "cost_estimate": _num(meta.get("cost_estimate"), float, 0.0),
            "model": meta.get("model"),
            "provider": meta.get("provider"),
        }

    usage = getattr(ev, "usage", None)
    if usage is None:
        return None
    # Mapping-like
    if hasattr(usage, "get"):
        pt = usage.get("prompt_tokens")
        ct = usage.get("completion_tokens")
        ce = usage.get("cost_estimate")
        model = usage.get("model")
        provider = usage.get("provider")
        
        # Only return usage if we have meaningful data
        if pt is None and ct is None and ce is None:
            return None
            
        return {
            "prompt_tokens": int(pt or 0),
            "completion_tokens": int(ct or 0),
            "cost_estimate": float(ce or 0.0),
            "model": model,
            "provider": provider,
        }
    # Attribute-style
    pt = getattr(usage, "prompt_tokens", None)
    ct = getattr(usage, "completion_tokens", None)
    ce = getattr(usage, "cost_estimate", None)
    model = getattr(usage, "model", None)
    provider = getattr(usage, "provider", None)
    if pt is None and ct is None and ce is None:
        return None
    return {
        "prompt_tokens": int(pt or 0),
        "completion_tokens": int(ct or 0),
        "cost_estimate": float(ce or 0.0),
        "model": model,
        "provider": provider,
    }

async def telemetry_tap(
    gen: AsyncGenerator[Any, None],
    *,
    agent_name: str,
    model: Optional[str],
    provider: Optional[str],
    session_id: Optional[str] = None,  # NEW: session_id parameter
    emit,  # logger.emit
) -> AsyncGenerator[Any, None]:
    """Yield the underlying stream unchanged while aggregating usage and emitting llm_response once."""
    
    # DEBUG: Log what we received
    # Removed debug print statement
    
    tp = 0
    tc = 0
    cost = 0.0
    seen_real_usage = False
    agg_model = model
    agg_provider = provider
    start = perf_counter()
    
    # NEW: Initialize TokenStats for real-time token counting
    token_stats = None
    live_tc = 0  # Live completion token count from real-time counting
    if model:
        try:
            from core.tools.logging.utils.token_handler import TokenStats
            token_stats = TokenStats()
        except ImportError:
            # TokenStats not available, fall back to envelope-only mode
            pass
    
    try:
        async for ev in gen:
            # NEW: Real-time token counting for each streaming chunk
            if token_stats and model:
                text = _get_text(ev)
                if text and text != "__USAGE_ENVELOPE__":
                    try:
                        chunk_tokens = token_stats.count_tokens(text, model)
                        live_tc += chunk_tokens
                    except Exception:
                        # Token counting failed, continue with envelope-only mode
                        pass
            
            # Detect usage envelope by the marker
            if getattr(ev, "content", None) == "__USAGE_ENVELOPE__":
                get_logger().emit("debug",message="tap saw envelope", category="telemetry", 
                         ev_type=type(ev),
                         has_metadata=hasattr(ev, "metadata"),
                         metadata=getattr(ev, "metadata", None))
                meta = getattr(ev, "metadata", {}) or {}
                
                # Robust conversion from str | int | float -> number
                def _num(x, *, is_float=False):
                    try:
                        return float(x) if is_float else int(float(x))
                    except Exception:
                        return 0.0 if is_float else 0
                
                # Use envelope as authoritative final totals (assignment, not addition)
                tp = _num(meta.get("prompt_tokens", 0))
                tc = _num(meta.get("completion_tokens", 0))
                cost = _num(meta.get("cost_estimate", 0.0), is_float=True)
                agg_model = meta.get("model") or agg_model
                agg_provider = meta.get("provider") or agg_provider
                
                # estimated = False only if we actually got non-zero usage
                seen_real_usage = bool(tp or tc or cost)
                
                # IMPORTANT: swallow the envelope so it never becomes agent output
                continue
            
            # Normal chunks pass through unchanged
            yield ev

            # harvest usage if present (for mid-stream usage data)
            u = _get_usage(ev)
            if u:
                tp += int(u.get("prompt_tokens", 0) or 0)
                tc += int(u.get("completion_tokens", 0) or 0)
                cost += float(u.get("cost_estimate", 0.0) or 0.0)
                agg_model = agg_model or u.get("model")
                agg_provider = agg_provider or u.get("provider")
                seen_real_usage = True
    finally:
        latency_ms = int((perf_counter() - start) * 1000)
        
        # NEW: Use provider's final count if available, otherwise use live count
        final_tc = tc if seen_real_usage else live_tc
        
        # DEBUG: Log what session_id we're about to emit
        # Removed debug print statements
        
        emit(
            "llm_response",
            agent_name=agent_name,
            model=agg_model,
            provider=agg_provider,
            status="success",
            tokens_prompt=tp,
            tokens_completion=final_tc,
            cost_estimate=cost,
            latency_ms=latency_ms,
            estimated=(not seen_real_usage),
            # NEW: Additional fields for real-time tracking
            estimated_live_tokens=live_tc if token_stats else None,
            final_provider_tokens=tc if seen_real_usage else None,
            # NEW: Include session_id if provided
            session_id=session_id,
        )
