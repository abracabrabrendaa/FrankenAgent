from typing import Any, Dict
from langgraph.types import Command
from .io_base import HitlIO

class HitlInvokeDriver:
    def __init__(self, app, io: HitlIO, thread_id: str):
        self.app = app
        self.io = io
        self.cfg = {"configurable": {"thread_id": thread_id}}

    def run(self, initial_input: Any) -> Dict[str, Any]:
        payload: Any = initial_input
        while True:
            result = self.app.invoke(payload, config=self.cfg)
            intr = (result or {}).get("__interrupt__")
            if not intr:
                return result
            intr0 = intr[0]
            req = dict(intr0.get("value") or {})
            token = intr0.get("id") or req.get("resume_token")
            if token and "resume_token" not in req:
                req["resume_token"] = token
            resp = self.io.ask(req)
            if "resume_token" not in resp and "resume_token" in req:
                resp["resume_token"] = req["resume_token"]
            payload = Command(resume=resp)
