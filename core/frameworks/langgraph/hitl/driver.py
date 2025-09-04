import warnings
from typing import Any, AsyncIterator, cast
from langgraph.types import Command
from .io_base import HitlIO
from .types import HitlRequest

class HitlDriver:
    """
    DEPRECATED: Use HitlInvokeDriver instead.
    
    This driver relies on event streaming and exception handling which is not
    the recommended approach for LangGraph 0.6.x+. The new HitlInvokeDriver
    uses invoke() method and checks for __interrupt__ as per current best practices.
    """
    def __init__(self, graph, io: HitlIO, thread_id: str):
        warnings.warn(
            "HitlDriver is deprecated. Use HitlInvokeDriver instead for LangGraph 0.6.x+",
            DeprecationWarning,
            stacklevel=2
        )
        self.graph = graph
        self.io = io
        self.thread_id = thread_id

    def _is_hitl_request(self, req: dict) -> bool:
        """Strict validation for HITL requests"""
        required = {"gate_id", "menu", "prompt"}
        return isinstance(req, dict) and required.issubset(req.keys())

    async def run(self, initial_input: Any) -> AsyncIterator[dict]:
        cfg = {"configurable": {"thread_id": self.thread_id}}
        async for ev in self.graph.astream_events(initial_input, config=cfg, version="v2"):
            # DEBUG: Dump every event name to see what's happening
            name = ev.get("event", "")
            print(f"[EV] {name}")  # dump every event
            
            if "interrupt" in name:  # catch on_interrupt/on_node_interrupt/etc.
                print(f"[HITL_DRIVER] interrupt event: {name}, keys={ev.get('data', {}).keys()}")
                print(f"[HITL_DRIVER] on_interrupt -> {list(ev['data'].keys())}")
                req = ev["data"].get("value") or ev["data"].get("interrupt_value")
                
                # Validate before calling I/O
                if not self._is_hitl_request(req):
                    yield ev  # Pass through non-HITL interrupts
                    continue
                
                # Extract gate_id for future dispatch
                gate_id = req.get("gate_id", "unknown")
                
                resp = self.io.ask(req)
                
                # CRITICAL: Extract decision and values for resume payload
                # The resume payload should match what the workflow expects
                
                # ✅ NORMALIZATION: Extract pure decision token
                raw = resp.get("decision")
                if hasattr(raw, "name"):                 # Enum-like
                    decision = raw.name
                else:
                    decision = str(raw).split(".")[-1]   # "HitlDecision.APPROVE" -> "APPROVE"
                decision = decision.upper().strip()
                
                print(f"[HITL_DRIVER] DEBUG: raw_decision={raw} -> normalized={decision}")
                
                resume_payload = {
                    "decision": decision,                # <-- pure token now
                    **(resp.get("values") or {}),
                }
                
                # CRITICAL: Enforce resume token echo for idempotency
                if "resume_token" not in resume_payload and "resume_token" in req:
                    resume_payload["resume_token"] = req["resume_token"]
                
                print(f"🔄 Resuming workflow with: {resume_payload}")
                
                # Resume natively
                async for ev2 in self.graph.astream_events(Command(resume=resume_payload), config=cfg, version="v2"):
                    yield ev2
            elif name == "on_chain_end":
                # Check if the node returned __interrupt__ (modern LangGraph pattern)
                data = ev.get("data", {})
                output = data.get("output", {})
                
                if isinstance(output, dict) and "__interrupt__" in output:
                    print(f"[HITL_DRIVER] detected __interrupt__ return from node: {output}")
                    interrupt_data = output["__interrupt__"]
                    
                    # Extract the interrupt payload
                    req = {}
                    if isinstance(interrupt_data, list) and len(interrupt_data) > 0:
                        first_item = interrupt_data[0]
                        if hasattr(first_item, 'value') and isinstance(first_item.value, dict):
                            req = dict(first_item.value)
                        elif isinstance(first_item, dict):
                            req = dict(first_item)
                        else:
                            print(f"[HITL_DRIVER] couldn't extract interrupt payload from {first_item}")
                            yield ev
                            continue
                    elif isinstance(interrupt_data, dict):
                        req = dict(interrupt_data)
                    else:
                        print(f"[HITL_DRIVER] couldn't extract interrupt payload from {interrupt_data}")
                        yield ev
                        continue
                    
                    # Validate before calling I/O
                    if not self._is_hitl_request(req):
                        yield ev  # Pass through non-HITL interrupts
                        continue
                    
                    # Extract gate_id for future dispatch
                    gate_id = req.get("gate_id", "unknown")
                    print(f"[HITL_DRIVER] handling HITL interrupt for gate: {gate_id}")
                    
                    resp = self.io.ask(req)
                    
                    # CRITICAL: Extract decision and values for resume payload
                    
                    # ✅ NORMALIZATION: Extract pure decision token
                    raw = resp.get("decision")
                    if hasattr(raw, "name"):                 # Enum-like
                        decision = raw.name
                    else:
                        decision = str(raw).split(".")[-1]   # "HitlDecision.APPROVE" -> "APPROVE"
                    decision = decision.upper().strip()
                    
                    print(f"[HITL_DRIVER] DEBUG: raw_decision={raw} -> normalized={decision}")
                    
                    resume_payload = {
                        "decision": decision,                # <-- pure token now
                        **(resp.get("values") or {}),
                    }
                    
                    # CRITICAL: Enforce resume token echo for idempotency
                    if "resume_token" not in resume_payload and "resume_token" in req:
                        resume_payload["resume_token"] = req["resume_token"]
                    
                    print(f"🔄 Resuming workflow with: {resume_payload}")
                    
                    # Resume natively
                    async for ev2 in self.graph.astream_events(Command(resume=resume_payload), config=cfg, version="v2"):
                        yield ev2
                else:
                    yield ev
            else:
                yield ev

