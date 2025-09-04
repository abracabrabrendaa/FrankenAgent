from typing import Dict, Any, Optional
from core.tools.logging.core.base import BaseSink

class EnvProbeSink(BaseSink):
    """
    A debug sink that enriches `env_probe` events with environment + logger details.
    Controlled via config so it's practically free when disabled.
    """

    def __init__(self, *,
                 include_environment: bool = True,
                 include_logging_state: bool = True,
                 include_sink_status: bool = True,
                 redact_keys: Optional[list[str]] = None,
                 sample_rate: float = 1.0):
        self.include_environment = include_environment
        self.include_logging_state = include_logging_state
        self.include_sink_status = include_sink_status
        self.redact_keys = set(redact_keys or [])
        self.sample_rate = sample_rate
        self._counter = 0

    def _should_sample(self) -> bool:
        if self.sample_rate >= 1.0:
            return True
        self._counter += 1
        return (self._counter % int(1 / max(self.sample_rate, 1e-6))) == 0

    def _redact(self, m: Dict[str, Any]) -> Dict[str, Any]:
        if not m:
            return m
        out = {}
        for k, v in m.items():
            if any(k.lower() in rk.lower() for rk in self.redact_keys):
                out[k] = "***redacted***"
            else:
                out[k] = v
        return out

    def handle(self, event: Dict[str, Any]):
        # optional: warn once on first use
        if not getattr(self, "_warned", False):
            import sys
            sys.stderr.write("[env_probe] Sink is deprecated; use env_probe_listener.\n")
            self._warned = True
        return
