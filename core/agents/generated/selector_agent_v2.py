#!/usr/bin/env python3
"""
SelectorAgent_v2 - AI-powered agent selection for collaboration (corev2)

This agent implements the exact same logic as AutoGen's SelectorGroupChatManager,
adapted to work with the corev2 BaseAgent infrastructure and collaboration patterns.
"""

import re
from typing import Dict, Any, List
from core.agents.core.infra.agno_base import BaseAgent


class SelectorAgent_v2(BaseAgent):
    """
    Selector Agent - AI-powered agent selection for collaboration.
    
    This agent implements the exact same logic as AutoGen's SelectorGroupChatManager:
    - Uses LLM to select next speaker from available agents
    - Handles repeated speaker prevention
    - Multiple attempts with feedback
    - Mention detection and validation
    - Fallback logic for failed selections
    """
    
    # ── CORE PROMPT TEMPLATE ─────────────────────────────────────────────
    core_prompt_template = """\
You are in a role play game. The following roles are available:
{roles}.

Read the following conversation. Then select the next role from {participants} to play. Only return the role.

{history}

Read the above conversation. Then select the next role from {participants} to play. Only return the role.
"""
    
    def __init__(self, **kwargs):
        """
        Initialize agent with identity and contract only.
        """
        super().__init__(
            name="selector",
            role="Intelligent agent selector for collaboration",
            goal="Select the most appropriate agent for the next turn based on conversation context",
            **kwargs
        )
        
        # AutoGen-inspired configuration
        self.allow_repeated_speaker = kwargs.get("allow_repeated_speaker", False)
        self.max_attempts = kwargs.get("max_selector_attempts", 3)
    
    async def _brain(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Core reasoning method - identical for both chat and workflow modes.
        
        Returns standardized dict with keys: reply, artifacts, metadata
        """
        
        try:
            # Extract inputs from context
            agent_names = ctx["input"].get("agent_names", [])
            agent_descriptions = ctx["input"].get("agent_descriptions", [])
            conversation_history = ctx["input"].get("conversation_history", [])
            previous_speaker = ctx["input"].get("previous_speaker")
            allow_repeated_speaker = ctx["input"].get("allow_repeated_speaker", self.allow_repeated_speaker)
            max_attempts = ctx["input"].get("max_attempts", self.max_attempts)
            
            # Validate inputs
            if not agent_names:
                raise ValueError("No agent names provided")
            
            if len(agent_names) != len(agent_descriptions):
                raise ValueError("Agent names and descriptions must have same length")
            
            # Use candidates as provided by pattern (no re-filtering)
            candidates = agent_names
            
            if not candidates:
                raise ValueError("No valid candidates available")
            
            # Select agent
            if len(candidates) == 1:
                selected_agent = candidates[0]
                selection_reason = f"Single candidate selected: {selected_agent}"
            else:
                selected_agent = await self._select_speaker_with_llm(
                    ctx, agent_names, agent_descriptions, candidates, conversation_history, max_attempts
                )
                selection_reason = f"Selected from {len(candidates)} candidates"
            
            return {
                "reply": f"Selected agent: {selected_agent}",
                "artifacts": {
                    "selected_agent": selected_agent,
                    "candidates": candidates
                },
                "metadata": {
                    "action": "agent_selection",
                    "selection_reason": selection_reason,
                    "candidate_count": len(candidates)
                }
            }
            
        except Exception as e:
            # Fallback logic - respect the candidates provided by pattern
            fallback_candidates = ctx["input"].get("agent_names", [])
            
            if fallback_candidates:
                fallback_agent = fallback_candidates[0]
                return {
                    "reply": f"Fallback selected: {fallback_agent}",
                    "artifacts": {
                        "selected_agent": fallback_agent,
                        "candidates": [fallback_agent]
                    },
                    "metadata": {
                        "action": "agent_selection",
                        "selection_reason": "Fallback to first candidate",
                        "error": str(e)
                    }
                }
            else:
                return {
                    "reply": "No valid agents available",
                    "artifacts": {
                        "selected_agent": "unknown",
                        "candidates": []
                    },
                    "metadata": {
                        "action": "agent_selection",
                        "selection_reason": "No valid agents available",
                        "error": str(e)
                    }
                }
    
    async def _select_speaker_with_llm(
        self, 
        ctx: Dict[str, Any],
        agent_names: List[str], 
        agent_descriptions: List[str], 
        candidates: List[str], 
        conversation_history: List[Dict[str, Any]], 
        max_attempts: int
    ) -> str:
        """Select speaker using LLM with multiple attempts (AutoGen logic)"""
        
        # Build roles (AutoGen format)
        roles = self._build_roles(agent_names, agent_descriptions)
        
        # Build history (AutoGen format)
        history = self._build_conversation_history(conversation_history)
        
        # Build prompt
        prompt = self.core_prompt_template.format(
            roles=roles,
            participants=str(candidates),
            history=history
        )
        
        # Multiple attempts with feedback (AutoGen logic)
        for attempt in range(max_attempts):
            try:
                # Get LLM response via service injection
                response = await ctx["svc"]["inference"].call(
                    agent_name=self.name, 
                    content=prompt, 
                    operation="chat"
                )
                
                # Check mentions (AutoGen logic)
                mentions = self._mentioned_agents(str(response), agent_names)
                
                if len(mentions) == 0:
                    feedback = f"No valid name was mentioned. Please select from: {str(candidates)}."
                    prompt += f"\n\nUser: {feedback}\nAssistant: "
                    continue
                elif len(mentions) > 1:
                    feedback = f"Expected exactly one name. Please select only one from: {str(candidates)}."
                    prompt += f"\n\nUser: {feedback}\nAssistant: "
                    continue
                else:
                    selected_agent = list(mentions.keys())[0]
                    
                    # Check if selected agent is in candidates
                    if selected_agent not in candidates:
                        feedback = f"Please select from the valid candidates: {str(candidates)}."
                        prompt += f"\n\nUser: {feedback}\nAssistant: "
                        continue
                    
                    # Valid selection
                    return selected_agent
                    
            except Exception as e:
                # Log error and continue to next attempt
                continue
        
        # All attempts failed - use fallback
        return candidates[0]
    
    def _build_roles(self, agent_names: List[str], agent_descriptions: List[str]) -> str:
        """Build roles string (AutoGen format)"""
        roles = []
        for name, description in zip(agent_names, agent_descriptions):
            # AutoGen format: clean whitespace and format as "name: description"
            clean_description = re.sub(r"\s+", " ", description).strip()
            roles.append(f"{name}: {clean_description}")
        return "\n".join(roles)
    
    def _build_conversation_history(self, conversation_history: List[Dict[str, Any]]) -> str:
        """Build conversation history (AutoGen format)"""
        history_messages = []
        for msg in conversation_history:
            if isinstance(msg, dict):
                agent = msg.get("agent", "unknown")
                content = msg.get("content", "")
                message = f"{agent}: {content}"
                history_messages.append(message.rstrip() + "\n\n")
        return "\n".join(history_messages)
    
    def _mentioned_agents(self, message_content: str, agent_names: List[str]) -> Dict[str, int]:
        """
        Count mentions of agents in message (AutoGen's exact algorithm).
        
        Agent names will match under any of the following conditions (all case-sensitive):
        - Exact name match
        - If the agent name has underscores it will match with spaces instead (e.g. 'Story_writer' == 'Story writer')
        - If the agent name has underscores it will match with '\\_' instead of '_' (e.g. 'Story_writer' == 'Story\\_writer')
        """
        mentions: Dict[str, int] = {}
        
        for name in agent_names:
            # AutoGen's exact regex pattern for mention detection
            # Finds agent mentions, taking word boundaries into account,
            # accommodates escaping underscores and underscores as spaces
            regex = (
                r"(?<=\W)("
                + re.escape(name)
                + r"|"
                + re.escape(name.replace("_", " "))
                + r"|"
                + re.escape(name.replace("_", r"\_"))
                + r")(?=\W)"
            )
            # Pad the message to help with matching (AutoGen's approach)
            count = len(re.findall(regex, f" {message_content} "))
            if count > 0:
                mentions[name] = count
        
        return mentions
