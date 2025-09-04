from dataclasses import dataclass
from typing import Any, Dict, Optional

@dataclass
class RenderPayload:
    node_name: str
    agent_name: str
    data: Dict[str, Any]            # mapped & filtered output fields
    metadata: Dict[str, Any]        # original payload (for tokens, cost, etc.)
    config: Optional[Any]           # your node_config, for show/hide rules
