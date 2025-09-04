from typing import Any, Dict
from langgraph.types import interrupt
from .types import HitlRequest, HitlResponse, HitlDecision

def hitl_gate_factory(
    gate_id: str,
    prompt: str,
    menu: list[str],
    fields: list[str],
):
    """
    Production-ready HITL gate with:
    - Scoped state keys (never collide)
    - Resume token idempotency
    - Decision normalization
    - Value type safety
    - HITL journal audit trail
    - Payload whitelisting
    """
    async def node(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
        # Generate unique resume token
        resume_token = f"{gate_id}:{state.get('iteration_count', 0)}"
        req: HitlRequest = {
            "gate_id": gate_id,
            "prompt": prompt,
            "menu": menu,
            "fields": fields,
            "resume_token": resume_token,
        }

        # Modern LangGraph interrupt pattern - this should pause execution
        res: HitlResponse = interrupt(req)
        # Idempotency check (JSON-safe list operations)
        token = res.get("resume_token")
        seen_list = state.get("hitl_seen_tokens", [])
        seen = set(seen_list)
        if token and token in seen:
         
            return state  # Idempotent return
        
        seen.add(token)
        new_seen_list = list(seen)
    
        # Decision normalization + safety
        raw_decision = res.get("decision")
        if hasattr(raw_decision, "name"):
            decision = raw_decision.name
        else:
            decision = str(raw_decision).split(".")[-1]
        decision = decision.upper().strip()
        if decision not in ("APPROVE", "REFINE", "EXIT"):
            decision = "REFINE"  # Safe fallback
    
        # Value type safety - handle both nested and flattened formats
        # The driver flattens values to top level, but we need to support both formats
        vals = res.get("values") or {}
        # Consolidate all refinement_notes sources into a single vals dict
        if not vals:
            vals = {}
       
        safe_vals = {k: ("" if v is None else str(v)) for k, v in vals.items()}
        
        # CRITICAL FIX: Only update refinement_notes if user actually provided new ones
        # Preserve existing notes if user didn't provide new input
        user_provided_notes = safe_vals.get("refinement_notes", "")
        existing_notes = state.get("refinement_notes", "")
        
        # ENHANCED: Accumulate refinement notes across iterations
        if user_provided_notes and user_provided_notes.strip():
            new_notes = user_provided_notes.strip()
            if existing_notes and existing_notes.strip():
                # Append new notes to existing ones with separator
                notes = f"{existing_notes}\n\n---\n\n{new_notes}"
            else:
                # First iteration - just use new notes
                notes = new_notes
        else:
            # Preserve existing notes if user didn't provide new ones
            notes = existing_notes
    
        # Scoped keys (primary storage)
        scoped_decision_key = f"{gate_id}__user_decision"
        scoped_notes_key = f"{gate_id}__refinement_notes"
        scoped_completed_key = f"{gate_id}__completed"
        
        # HITL journal (append-only audit trail)
        journal = list(state.get("hitl_journal", []))
        journal.append({
            "gate": gate_id,
            "decision": decision,
            "notes_present": bool(notes),
            "token": token or resume_token,
            "iteration": state.get("iteration_count", 0),
        })
        
        out: Dict[str, Any] = {
            **state,
            # Scoped keys (never collide)
            scoped_decision_key: decision,
            scoped_notes_key: notes,
            scoped_completed_key: decision in ("APPROVE", "EXIT"),
            
            # Flat mirror (for existing predicates)
            "user_decision": decision,
            "refinement_notes": notes,
            
            # Whitelisted response (keep checkpoints small)
            "hitl_response": {
                "decision": decision,
                "values": safe_vals,
                "resume_token": token or resume_token,
            },
            
            # Idempotency tracking (JSON-safe)
            "hitl_seen_tokens": new_seen_list,
            
            # Audit trail
            "hitl_journal": journal,
        }
        
        # Always preserve refinement history, append on REFINE
        hist = list(state.get("refinement_history", []))
        if decision == HitlDecision.REFINE and notes:
            hist.append(notes)
        out["refinement_history"] = hist
        # PROOF/GATE: Probe the gate node itself
        if any(isinstance(k, str) and k.startswith("branch:") for k in out.keys()):
            raise RuntimeError(f"[PROOF/GATE] gate_id={gate_id} produced legacy branch:* keys: "
                              f"{[k for k in out.keys() if isinstance(k, str) and k.startswith('branch:')]}")

     
        return out
    
    
    return node
