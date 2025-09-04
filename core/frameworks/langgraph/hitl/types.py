from enum import Enum
from typing import TypedDict, Dict, List

class HitlDecision(str, Enum):
    APPROVE = "APPROVE"
    REFINE = "REFINE"
    EXIT = "EXIT"

class HitlRequest(TypedDict):
    gate_id: str
    prompt: str
    menu: List[str]
    fields: List[str]
    resume_token: str

class HitlResponse(TypedDict):
    decision: HitlDecision
    values: Dict[str, str]
    resume_token: str

