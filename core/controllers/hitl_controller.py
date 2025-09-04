#!/usr/bin/env python3
"""
HITL Controller - Resume-token protocol to prevent duplicate/late resumes

This controller implements the surgical audit pattern:
- Generate a nonce per interrupt
- Require it on resume
- Consume exactly once
- Fail fast on duplicate resumes
- Single-flight guard per thread
- Route auditing for node execution

Integrates with HitlAudit for complete execution tracing.
"""

import secrets
from typing import Dict, Any, Optional
from langgraph.types import Command
from core.observability.hitl_audit import get_hitl_audit
from core.controllers.locks import with_thread_lock


def _extract_interrupt(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract interrupt data from LangGraph result"""
    ints = result.get("__interrupt__", [])
    return getattr(ints[0], "value", None) if ints else None


async def run_workflow(app, thread_id: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Start a new workflow. If it hits HITL, store the interrupt with a resume token.
    
    NEVER auto-resume - that's the key point!
    Protected by single-flight guard.
    """
    async with with_thread_lock(thread_id):
        audit = get_hitl_audit()
        
        await audit.log(thread_id, "RUN_START", {
            "inputs_keys": list(inputs.keys()),
            "app_type": type(app).__name__
        })
        
        # Call LangGraph with initial inputs
        out = await app.ainvoke(inputs, config={"configurable": {"thread_id": thread_id}})
        
        # Check if we got an interrupt
        intr = _extract_interrupt(out)
        if intr:
            # Generate unique resume token
            token = secrets.token_hex(8)
            intr_with_token = {**intr, "_resume_token": token}
            
            # Mark as pending in audit system
            await audit.mark_pending(thread_id, intr_with_token, token)
            
            await audit.log(thread_id, "HITL_INTERRUPT_RAISED", {
                "token": token,
                "interrupt_keys": list(intr.keys())
            })
            
            return {
                "status": "PAUSED", 
                "thread_id": thread_id, 
                "interrupt": intr_with_token
            }
        
        # No interrupt - workflow completed
        await audit.log(thread_id, "RUN_COMPLETE", {
            "result_keys": list(out.keys()) if isinstance(out, dict) else ["non_dict_result"]
        })
        
        return {"status": "DONE", "thread_id": thread_id, "result": out}


async def resume_workflow(app, thread_id: str, decision: Dict[str, Any]) -> Dict[str, Any]:
    """
    Resume a paused workflow. Only works with valid resume token.
    
    Fails fast on duplicate resumes, wrong tokens, or no pending interrupts.
    Protected by single-flight guard.
    """
    async with with_thread_lock(thread_id):
        audit = get_hitl_audit()
        
        await audit.log(thread_id, "RESUME_REQUEST", {
            "decision_keys": list(decision.keys()),
            "has_token": "_resume_token" in decision
        })
        
        # Check if there's a pending interrupt for this thread
        pending = await audit.get_pending_state(thread_id)
        if not pending:
            await audit.log(thread_id, "RESUME_NO_PENDING", {
                "error": "NO_PENDING_INTERRUPT"
            })
            return {
                "status": "ERROR", 
                "code": "NO_PENDING_INTERRUPT", 
                "thread_id": thread_id
            }
        
        # Validate resume token
        token = decision.get("_resume_token")
        if not token:
            await audit.log(thread_id, "RESUME_NO_TOKEN", {
                "error": "MISSING_RESUME_TOKEN"
            })
            return {
                "status": "ERROR", 
                "code": "MISSING_TOKEN", 
                "thread_id": thread_id
            }
        
        # Consume token exactly once
        token_valid = await audit.consume_pending(thread_id, token)
        if not token_valid:
            await audit.log(thread_id, "RESUME_TOKEN_MISMATCH", {
                "expected": pending.get("token"),
                "got": token,
                "error": "BAD_TOKEN"
            })
            return {
                "status": "ERROR", 
                "code": "BAD_TOKEN", 
                "thread_id": thread_id
            }
        
        # Resume with Command(resume=...) - this is the correct pattern
        resume_data = {k: v for k, v in decision.items() if k != "_resume_token"}
        
        await audit.log(thread_id, "RESUME_EXECUTING", {
            "resume_data_keys": list(resume_data.keys())
        })
        
        out = await app.ainvoke(
            Command(resume=resume_data),
            config={"configurable": {"thread_id": thread_id}},
        )
        
        # Check if we got another interrupt
        intr = _extract_interrupt(out)
        if intr:
            # Multi-step HITL: issue a NEW token
            token2 = secrets.token_hex(8)
            intr2 = {**intr, "_resume_token": token2}
            
            await audit.mark_pending(thread_id, intr2, token2)
            
            await audit.log(thread_id, "HITL_INTERRUPT_RAISED_AGAIN", {
                "token": token2,
                "interrupt_keys": list(intr.keys())
            })
            
            return {
                "status": "PAUSED", 
                "thread_id": thread_id, 
                "interrupt": intr2
            }
        
        # No more interrupts - workflow completed
        await audit.log(thread_id, "RESUME_COMPLETE", {
            "result_keys": list(out.keys()) if isinstance(out, dict) else ["non_dict_result"]
        })
        
        return {"status": "DONE", "thread_id": thread_id, "result": out}


async def get_workflow_status(thread_id: str) -> Dict[str, Any]:
    """Get current status of a workflow thread"""
    audit = get_hitl_audit()
    pending = await audit.get_pending_state(thread_id)
    
    if pending:
        return {
            "status": "PAUSED",
            "thread_id": thread_id,
            "pending_since": pending.get("created_at"),
            "interrupt_keys": list(pending.get("interrupt", {}).keys())
        }
    else:
        return {
            "status": "UNKNOWN",
            "thread_id": thread_id,
            "note": "No pending state found - may be completed or never started"
        }


async def get_audit_trail(thread_id: str) -> Dict[str, Any]:
    """Get complete audit trail for a thread (for debugging)"""
    audit = get_hitl_audit()
    events = await audit.get_events(thread_id)
    pending = await audit.get_pending_state(thread_id)
    
    return {
        "thread_id": thread_id,
        "events": events,
        "pending_state": pending,
        "event_count": len(events)
    }


# Route audit functions for tracking node execution
async def log_node_execution(thread_id: str, node_name: str, event_type: str = "NODE_EXEC") -> None:
    """Log node execution for route auditing"""
    audit = get_hitl_audit()
    await audit.log(thread_id, event_type, {
        "node": node_name,
        "execution_type": "node"
    })


async def log_interrupt_raised(thread_id: str, interrupt_data: Dict[str, Any]) -> None:
    """Log when an interrupt is raised for route auditing"""
    audit = get_hitl_audit()
    await audit.log(thread_id, "INTERRUPT_RAISED", {
        "payload_keys": list(interrupt_data.keys()),
        "execution_type": "interrupt"
    })


async def log_stream_event(thread_id: str, event: Dict[str, Any]) -> None:
    """Log stream events for route auditing (when using .astream)"""
    audit = get_hitl_audit()
    
    # Extract relevant event information
    event_type = event.get("event", "unknown")
    data = event.get("data", {})
    
    if "node" in event:
        await log_node_execution(thread_id, event["node"], "NODE_EXEC")
    
    if "interrupt" in event:
        await log_interrupt_raised(thread_id, event["interrupt"])
    
    # Log other relevant events
    if event_type in ["on_chain_start", "on_chain_end", "on_tool_start", "on_tool_end"]:
        node_name = data.get("name") or data.get("run_name") or "unknown"
        await audit.log(thread_id, f"STREAM_{event_type.upper()}", {
            "node": node_name,
            "event_type": event_type
        })
