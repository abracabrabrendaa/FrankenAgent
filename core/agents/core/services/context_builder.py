#!/usr/bin/env python3
"""
Context Builder v2 - Policy-Driven Prompt Formatting

This module provides policy-driven context formatting that enforces deterministic
layout: sticky system + recent conversation + summarized older content + hard cap.
"""

from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class ContextPolicy:
    max_tokens: int = 6_000
    sticky_system_tokens: int = 1_000  # Always include system context
    recent_window_tokens: int = 3_000   # Recent conversation window
    summarize_prefix_tokens: int = 2_000 # Summarized older content

class ContextBuilder:
    def __init__(self, policy: ContextPolicy | None = None):
        self.policy = policy or ContextPolicy()
    
    @staticmethod
    def inject_context(core_prompt: str, ctx: Dict[str, Any]) -> str:
        """
        Static method to inject standardized context into agent prompts.
        
        Injection Order:
        1. Core Prompt (agent's business logic template)
        2. OPERATING INSTRUCTIONS (agent goal)
        3. ROLE (agent role)
        4. BACKSTORY (agent backstory)
        5. USER REQUEST (user's input)
        6. WORKFLOW CONTEXT (workflow state)
        7. INPUT (raw payload)
        8. SESSION (session metadata)
        9. CONVERSATION HISTORY (recent messages)
        
        Args:
            core_prompt: Agent's base prompt template
            ctx: Assembled context dict
            
        Returns:
            Formatted prompt with context injected
        """
        sections = []
        
        # 1. Core Prompt (agent's business logic template)
        sections.append(str(core_prompt))
        
        # 2. OPERATING INSTRUCTIONS (agent goal)
        if ctx.get("meta", {}).get("goal"):
            sections.append("OPERATING INSTRUCTIONS:\n" + str(ctx["meta"]["goal"]))
        
        # 3. ROLE (agent role)
        if ctx.get("meta", {}).get("role"):
            sections.append("ROLE:\n" + str(ctx["meta"]["role"]))
        
        # 4. BACKSTORY (agent backstory)
        if ctx.get("meta", {}).get("backstory"):
            sections.append("BACKSTORY:\n" + str(ctx["meta"]["backstory"]))
        
        # 5. USER REQUEST (user's input)
        if ctx.get("user_text"):
            sections.append("USER REQUEST:\n" + str(ctx["user_text"]))
        
        # 6. WORKFLOW CONTEXT (workflow state)
        if ctx.get("meta", {}).get("workflow_context"):
            sections.append("WORKFLOW CONTEXT:\n" + str(ctx["meta"]["workflow_context"]))
        
        # 7. INPUT (raw payload)
        if ctx.get("input"):
            sections.append("INPUT:\n" + str(ctx["input"]))
        
        # 8. SESSION (session metadata)
        session_info = []
        if ctx.get("meta", {}).get("session_id"):
            session_info.append(f"Session ID: {ctx['meta']['session_id']}")
        if ctx.get("meta", {}).get("turn_number"):
            session_info.append(f"Turn: {ctx['meta']['turn_number']}")
        if ctx.get("meta", {}).get("mode"):
            session_info.append(f"Mode: {ctx['meta']['mode']}")
        
        if session_info:
            sections.append("SESSION:\n" + "\n".join(session_info))
        
        # 9. CONVERSATION HISTORY (recent messages)
        if ctx.get("history"):
            sections.append("CONVERSATION HISTORY:\n" + str(ctx["history"]))
        
        # Join all sections with double newlines for readability
        return "\n\n".join(sections)
    
    def to_agent_prompt(self, ctx: dict, config: dict | None = None) -> dict:
        """
        Build agent-ready prompt with config-driven field inclusion.
        
        Args:
            ctx: Raw context from assembler
            config: Engine-specific config from config/context_injection.yaml
        """
        # Apply config-driven field inclusion
        if config:
            # Override token policy from config
            if "include_history" in config and "policy" in config["include_history"]:
                policy = config["include_history"]["policy"]
                if "recent_tokens" in policy:
                    self.policy.recent_window_tokens = policy["recent_tokens"]
                if "summarize_prefix" in policy:
                    self.policy.summarize_prefix_tokens = policy["summarize_prefix"]
            
            # Override memory limits from config
            memory_limit = config.get("include_memory", {}).get("limit", 20)
        else:
            memory_limit = 20
        
        # Enforce deterministic policy: sticky + recent + summarized + hard cap
        sys = [{"role": "system", "content": ctx["core"]["core_prompt"], "meta": {"sticky": True}}]
        msgs = ctx.get("history", [])
        
        # Take recent window by token budget
        recent = self._take_recent_by_tokens(msgs, self.policy.recent_window_tokens)
        
        # Summarize prefix if needed
        prefix = msgs[:-len(recent)] if recent else msgs
        summary = self._summarize_if_needed(prefix, self.policy.summarize_prefix_tokens)
        
        # Apply memory limit from recipe
        memory_snippets = ctx.get("memory", [])[:memory_limit]
        
        # Enforce hard cap
        final = self._enforce_cap(sys + summary + recent, self.policy.max_tokens)
        
        return {
            "system": ctx["core"]["core_prompt"],
            "goal": ctx["core"]["goal"],
            "backstory": ctx["core"]["backstory"],
            "memory_snippets": memory_snippets,
            "messages": final,
            "policy_applied": {
                "total_tokens": self._estimate_tokens(final),
                "max_tokens": self.policy.max_tokens,
                "config_applied": bool(config)
            }
        }
    
    def _take_recent_by_tokens(self, messages: List[Dict[str, Any]], token_budget: int) -> List[Dict[str, Any]]:
        """Take recent messages within token budget"""
        if not messages:
            return []
        
        # Start from end, work backwards
        total_tokens = 0
        recent = []
        for msg in reversed(messages):
            msg_tokens = self._estimate_tokens([msg])
            if total_tokens + msg_tokens <= token_budget:
                recent.insert(0, msg)
                total_tokens += msg_tokens
            else:
                break
        
        return recent
    
    def _summarize_if_needed(self, messages: List[Dict[str, Any]], threshold: int) -> List[Dict[str, Any]]:
        """Summarize messages if they exceed token threshold"""
        if not messages:
            return []
        
        total_tokens = self._estimate_tokens(messages)
        if total_tokens > threshold:
            return [{"role": "system", "content": f"[Summarized {len(messages)} previous messages]", "channel": "summary"}]
        
        return messages
    
    def _enforce_cap(self, messages: List[Dict[str, Any]], max_tokens: int) -> List[Dict[str, Any]]:
        """Enforce hard token cap"""
        if not messages:
            return []
        
        total_tokens = self._estimate_tokens(messages)
        if total_tokens <= max_tokens:
            return messages
        
        # Trim from oldest (excluding sticky system)
        sticky = [m for m in messages if m.get("meta", {}).get("sticky")]
        non_sticky = [m for m in messages if not m.get("meta", {}).get("sticky")]
        
        # Keep sticky, trim non-sticky to fit
        available_tokens = max_tokens - self._estimate_tokens(sticky)
        trimmed = []
        for msg in non_sticky:
            msg_tokens = self._estimate_tokens([msg])
            if self._estimate_tokens(trimmed) + msg_tokens <= available_tokens:
                trimmed.append(msg)
            else:
                break
        
        return sticky + trimmed
    
    def _estimate_tokens(self, messages: List[Dict[str, Any]]) -> int:
        """Rough token estimation"""
        return sum(len(str(m.get("content", ""))) // 4 for m in messages)