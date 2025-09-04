from abc import ABC, abstractmethod
from typing import Dict, Any
from .types import HitlRequest, HitlResponse

class HitlIO(ABC):
    @abstractmethod
    def ask(self, req: Dict[str, Any]) -> HitlResponse: ...

