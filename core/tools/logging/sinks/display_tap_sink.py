import json
import os
from datetime import datetime
from core.tools.logging.core.base import BaseSink

class DisplayTapSink(BaseSink):
    """Non-intrusive mirror: forwards to real DisplaySink and logs raw event to a file."""
    def __init__(self, real_sink, path=None):
        self.sink = real_sink
        self.path = path or os.getenv("DISPLAY_TAP_PATH", "/tmp/display_tap.jsonl")
        self.errors = 0

    def _append(self, rec: dict):
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, default=str, ensure_ascii=False) + "\n")
        except Exception:
            self.errors += 1

    # adopt the exact method DisplaySink uses (handle vs enqueue)
    def handle(self, event: dict):
        self._append({
            "_ts": datetime.utcnow().isoformat() + "Z",
            "_tap": "pre-handle",
            "class": self.sink.__class__.__name__,
            "event_preview": {k: type(v).__name__ for k,v in (event or {}).items()},
            "event_type": event.get("event_type") if isinstance(event, dict) else None
        })
        out = self.sink.handle(event)
        self._append({"_tap": "post-handle"})
        return out

    def flush(self):
        if hasattr(self.sink, "flush"):
            return self.sink.flush()

    # expose anything the manager expects (optional)
    def __getattr__(self, name):
        return getattr(self.sink, name)
