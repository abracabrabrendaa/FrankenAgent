from typing import Any, Dict, List

def extract_agent_fields(
    raw: Dict[str, Any],
    outputs: List[str],
    field_mapping: Dict[str, str]
) -> Dict[str, Any]:
    """
    1. For each desired output name:
       a. If raw has it directly, use it.
       b. Else if it's in field_mapping, resolve nested path.
    2. Returns a flat dict { display_name: value }.
    """
    def lookup(path: str, source: Dict[str, Any]) -> Any:
        cur = source
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur

    mapped: Dict[str, Any] = {}
    for out in outputs:
        if out in raw:
            mapped[out] = raw[out]
        elif out in field_mapping:
            val = lookup(field_mapping[out], raw)
            if val is not None:
                mapped[out] = val
    # fallback: if no outputs defined, return everything
    return mapped or dict(raw)
