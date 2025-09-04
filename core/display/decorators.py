
from functools import wraps
from typing import Callable, Awaitable, Dict, Any

from .render_payload import RenderPayload
from .extractor import extract_agent_fields

def with_agent_mapping(renderer: Callable[[RenderPayload], Awaitable[None]]):
    """
    Wraps an agent_output renderer so that
    1. It pulls out node_name, agent_name, outputs & field_mapping.
    2. Builds a RenderPayload.
    3. Calls the original renderer.
    """
    @wraps(renderer)
    async def wrapper(raw_payload: Dict[str, Any]):
        outputs       = raw_payload.get("config", {}).get("outputs", [])
        field_map     = raw_payload.get("config", {}).get("field_mapping", {})
        mapped_fields = extract_agent_fields(raw_payload.get("output", {}), outputs, field_map)

        payload = RenderPayload(
            node_name = raw_payload.get("node_name", "?"),
            agent_name= raw_payload.get("agent_name", "?"),
            data      = mapped_fields,
            metadata  = raw_payload,
            config    = raw_payload.get("config")
        )
        await renderer(payload)
    return wrapper
