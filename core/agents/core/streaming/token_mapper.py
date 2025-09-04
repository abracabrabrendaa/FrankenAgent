from typing import Any, Tuple, Optional

def extract_token(ev: Any) -> Tuple[Optional[str], Optional[str]]:
    """
    Normalize upstream events into (incremental, cumulative).
    - incremental: single new token (delta/token)
    - cumulative: whole text-so-far (content/text)
    """
    if isinstance(ev, dict):
        inc = ev.get("delta") or ev.get("token")
        cum = ev.get("content") or ev.get("text")
        return (str(inc) if inc else None, str(cum) if cum else None)
    inc = getattr(ev, "delta", None) or getattr(ev, "token", None)
    cum = getattr(ev, "content", None) or getattr(ev, "text", None)
    return (str(inc) if inc else None, str(cum) if cum else None)
