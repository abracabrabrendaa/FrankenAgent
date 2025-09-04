#!/usr/bin/env python3

"""
Workflow-Scoped Token and Cost Tracking
Tracks tokens and costs for a single workflow run only.
"""


from datetime import datetime
from typing import Dict, Optional, Any, TypedDict
from collections import defaultdict


class AgentUsage(TypedDict):
    tokens: int
    cost: float
    calls: int
    model: str
    provider: str
    last_used: Optional[datetime]


class ModelUsage(TypedDict):
    tokens: int
    cost: float
    calls: int
    agents: set[str]


class WorkflowTokenTracker:
    """
    Tracks token and cost usage for a single workflow run.
    Provides per-agent and per-model breakdowns.
    """
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reset the tracker for a new workflow run."""
        self.start_time = datetime.now()
        self.total_tokens = 0
        self.total_cost = 0.0
        self.total_calls = 0
        self.agent_usage: Dict[str, AgentUsage] = defaultdict(lambda: {
            "tokens": 0, 
            "cost": 0.0, 
            "calls": 0,
            "model": "unknown",
            "provider": "unknown",
            "last_used": None
        })
        self.model_usage: Dict[str, ModelUsage] = defaultdict(lambda: {
            "tokens": 0, 
            "cost": 0.0, 
            "calls": 0,
            "agents": set()
        })
    
    def record_agent_run(
        self, 
        agent_name: str, 
        tokens_prompt: int = 0, 
        tokens_completion: int = 0, 
        cost_estimate: float = 0.0,
        model: str = "unknown",
        provider: str = "unknown"
    ):
        """
        Record an agent run with its token and cost data.
        
        Args:
            agent_name: Name of the agent that ran
            tokens_prompt: Number of prompt tokens
            tokens_completion: Number of completion tokens  
            cost_estimate: Estimated cost for this run
            model: LLM model used (e.g., "gpt-4o", "claude-3.5-sonnet")
            provider: LLM provider (e.g., "openai", "anthropic", "deepseek", "local")
        """
        # Ensure we have valid numeric values
        tokens_prompt = tokens_prompt or 0
        tokens_completion = tokens_completion or 0
        cost_estimate = cost_estimate or 0.0
        model = model or "unknown"
        provider = provider or "unknown"
        
        total_tokens = tokens_prompt + tokens_completion
        timestamp = datetime.now()
        
        # Update totals
        self.total_tokens += total_tokens
        self.total_cost += cost_estimate
        self.total_calls += 1
        
        # Update agent usage
        self.agent_usage[agent_name]["tokens"] += total_tokens
        self.agent_usage[agent_name]["cost"] += cost_estimate
        self.agent_usage[agent_name]["calls"] += 1
        self.agent_usage[agent_name]["model"] = model
        self.agent_usage[agent_name]["provider"] = provider
        self.agent_usage[agent_name]["last_used"] = timestamp
        
        # Update model usage
        self.model_usage[model]["tokens"] += total_tokens
        self.model_usage[model]["cost"] += cost_estimate
        self.model_usage[model]["calls"] += 1
        self.model_usage[model]["agents"].add(agent_name)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the workflow run."""
        duration = datetime.now() - self.start_time
        
        return {
            "workflow_duration_ms": int(duration.total_seconds() * 1000),
            "totals": {
                "tokens": self.total_tokens,
                "cost": round(self.total_cost, 6),
                "calls": self.total_calls
            },
            "by_agent": dict(self.agent_usage),
            "by_model": {
                model: {
                    "tokens": data["tokens"],
                    "cost": data["cost"],
                    "calls": data["calls"],
                    "agents": list(data["agents"])
                }
                for model, data in self.model_usage.items()
            }
        }
    
    def print_summary(self):
        """Print a formatted summary of the workflow run."""
        summary = self.get_summary()
        
        print(f"\n{'='*60}")
        print("💰 THIS WORKFLOW RUN - TOKEN & COST SUMMARY")
        print(f"{'='*60}")
        
        # Overall totals
        totals = summary["totals"]
        duration_ms = summary["workflow_duration_ms"]
        print(f"⏱️  Duration: {duration_ms}ms")
        print(f"📊 Total Tokens: {totals['tokens']:,}")
        print(f"💰 Total Cost: ${totals['cost']:.6f}")
        print(f"🔄 Total Calls: {totals['calls']}")
        
        # By agent (with model and provider info)
        if summary["by_agent"]:
            print(f"\n🤖 BY AGENT (This Run):")
            print("-" * 50)
            for agent, data in sorted(summary["by_agent"].items(), key=lambda x: x[1]["cost"], reverse=True):
                model = data["model"] or "unknown"
                provider = data.get("provider", "unknown")
                print(f"   {agent}:")
                print(f"     📝 Tokens: {data['tokens']:,}")
                print(f"     💰 Cost: ${data['cost']:.6f}")
                print(f"     🔄 Calls: {data['calls']}")
                print(f"     🤖 Model: {model}")
                print(f"     🏢 Provider: {provider}")
        
        # By model
        if summary["by_model"]:
            print(f"\n🔧 BY MODEL (This Run):")
            print("-" * 50)
            for model, data in sorted(summary["by_model"].items(), key=lambda x: x[1]["cost"], reverse=True):
                agents = ", ".join(data["agents"])
                print(f"   {model}:")
                print(f"     📝 Tokens: {data['tokens']:,}")
                print(f"     💰 Cost: ${data['cost']:.6f}")
                print(f"     🔄 Calls: {data['calls']}")
                print(f"     🤖 Used by: {agents}")
        
        print(f"{'='*60}\n")


# Global workflow tracker instance
_workflow_tracker = WorkflowTokenTracker()


def get_workflow_tracker() -> WorkflowTokenTracker:
    """Get the global workflow token tracker instance."""
    return _workflow_tracker


def reset_workflow_tracker():
    """Reset the workflow tracker for a new run."""
    _workflow_tracker.reset()


def record_workflow_agent_run(
    agent_name: str, 
    tokens_prompt: int = 0, 
    tokens_completion: int = 0, 
    cost_estimate: float = 0.0,
    model: str = "unknown",
    provider: str = "unknown"
):
    """Record an agent run in the workflow tracker."""
    _workflow_tracker.record_agent_run(
        agent_name, tokens_prompt, tokens_completion, cost_estimate, model, provider
    )


def print_workflow_summary():
    """Print the workflow run summary."""
    _workflow_tracker.print_summary()


def get_workflow_summary() -> Dict[str, Any]:
    """Get the workflow run summary data."""
    return _workflow_tracker.get_summary() 