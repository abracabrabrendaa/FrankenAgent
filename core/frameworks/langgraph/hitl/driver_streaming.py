# core/frameworks/langgraph/hitl/driver_streaming.py
from typing import Any, Dict, Union
from copy import deepcopy
from langgraph.types import Command
from .io_base import HitlIO
from .types import HitlResponse

class HitlStreamDriver:
    """
    Single-stream, restart-on-resume driver.
    - Never nests a second astream.
    - On any interrupt (native or sentinel), break the current stream
      and restart with Command(resume=...).
    - Driver never routes; controller/policy decides.
    """

    def __init__(self, graph, io: HitlIO, thread_id: str):
        self.graph = graph
        self.io = io
        self.cfg = {"configurable": {"thread_id": thread_id}}
        self._resume_seq = 0  # proves single-stream: increments per resume

    @staticmethod
    def _normalize_resume(req: Dict[str, Any], resp: Union[Dict[str, Any], HitlResponse]) -> Dict[str, Any]:
        r = deepcopy(req)  if isinstance(req, dict)  else {}
        s = deepcopy(resp) if isinstance(resp, dict) else {}
        raw = s.get("decision")
        decision = getattr(raw, "name", str(raw)).split(".")[-1].upper().strip()        
        payload: Dict[str, Any] = {"decision": decision}
        vals = s.get("values") or {}

        if isinstance(vals, dict):
            payload.update(vals)  # ✅ This flattens values to top level
       
        
        token = s.get("resume_token") or r.get("resume_token")
        
        if token:
            payload.setdefault("resume_token", token)
   
        
        return payload

    @staticmethod
    def _derive_state_update(resume_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Persist HITL decision so policy edges can route. Only business fields.
        """
        upd: Dict[str, Any] = {}
        decision = (resume_payload.get("decision") or "").strip().upper()
        if decision:
            upd["user_decision"] = decision

        note = resume_payload.get("refinement_notes")
        if isinstance(note, str) and note.strip():
            upd["refinement_notes"] = note.strip()

        # No orchestration/latch fields here.
        return upd

    @staticmethod
    def _extract_intr_req(intr_obj: Any) -> Dict[str, Any]:
        # Accept Interrupt(value=..., id=...) or dict-shaped {"value":..., "id":...}
        if isinstance(intr_obj, dict):
            req = dict(intr_obj.get("value") or {})
            tok = intr_obj.get("id") or req.get("resume_token")
        else:
            req = dict(getattr(intr_obj, "value", {}) or {})
            tok = getattr(intr_obj, "id", None) or req.get("resume_token")
        if tok and "resume_token" not in req:
            req["resume_token"] = tok
        return req

    async def run(self, initial_input: Any):
        payload: Any = initial_input
        
   
        
        while True:
            seq = self._resume_seq  # tag all events from this stream   
            
            async for ev in self.graph.astream_events(payload, config=self.cfg, version="v2"):
                # tag (provable single-stream)
                ev["data"] = (ev.get("data") or {})
                ev["data"]["_resume_seq"] = seq

                name = ev.get("event", "")
                data = ev["data"]

                # 1) Native interrupt → RESTART (do NOT inline)
                if name == "on_interrupt":
                    req = data.get("value") or data.get("interrupt_value") or {}
                    resp = self.io.ask(req)
                    normalized = self._normalize_resume(req, resp)
                    state_update = self._derive_state_update(normalized)  # NEW: Generate state update
                    payload = Command(resume=normalized, update=state_update)  # MODIFIED: Include state update
                    self._resume_seq += 1
                    break  # restart outer while with the resume Command

                # 2) Sentinel in stream chunk → RESTART
                if name == "on_chain_stream":
                    chunk = data.get("chunk")
                    if isinstance(chunk, dict) and "__interrupt__" in chunk:
                        intrs = chunk["__interrupt__"]
                        if isinstance(intrs, (list, tuple)) and intrs:
                            req = self._extract_intr_req(intrs[0])
                            resp = self.io.ask(req)
                            normalized = self._normalize_resume(req, resp)
                            state_update = self._derive_state_update(normalized)  # NEW: Generate state update
                            payload = Command(resume=normalized, update=state_update)  # MODIFIED: Include state update
                            self._resume_seq += 1
                            break  # restart

                # 3) End frame may carry sentinel → RESTART if present; otherwise just pass through
                if name == "on_chain_end":
                    out = data.get("output") or data.get("value") or {}
                    
                    if isinstance(out, dict) and "__interrupt__" in out:
                        intrs = out["__interrupt__"]
                        if isinstance(intrs, (list, tuple)) and intrs:
                            req = self._extract_intr_req(intrs[0])
                            resp = self.io.ask(req)
                            normalized = self._normalize_resume(req, resp)
                            state_update = self._derive_state_update(normalized)  # NEW: Generate state update
                            payload = Command(resume=normalized, update=state_update)  # MODIFIED: Include state update
                            self._resume_seq += 1
                            break  # restart
                    
                    # Check if this is a Command object (goto, resume, etc.)
                    if not isinstance(out, dict) and hasattr(out, 'goto'):
                        pass
                    elif not isinstance(out, dict) and hasattr(out, 'resume'):
                        pass
                    
                    # normal node/graph end frame: just forward it; DO NOT end here
                    yield ev
                    continue

                # Forward all other events
                yield ev

            else:
                # Stream exhausted without break: end
               
                return

            # we broke due to an interrupt → restart with Command(resume=..., update=...)
            continue
