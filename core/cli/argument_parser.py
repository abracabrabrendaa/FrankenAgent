"""
Simple argument parsing for CLI applications
"""

import argparse
from typing import Dict, Any


def create_argument_parser(configs: Dict[str, Dict[str, Any]], prog_name: str = "mvp") -> argparse.ArgumentParser:
    """
    Create the argument parser with dynamic workflow subcommands.
    
    Args:
        configs: Dictionary of workflow configurations
        prog_name: Program name for the parser
        
    Returns:
        Configured argument parser
    """
    parser = argparse.ArgumentParser(prog=prog_name, description="MVP System CLI")
    sub = parser.add_subparsers(dest="cmd", required=True, help="Available commands")
    
    # "list" command
    sub.add_parser("list", help="List available workflows")
    
    # "autogen" command
    autogen_parser = sub.add_parser("autogen", help="Run AutoGen compatibility")
    autogen_parser.add_argument("task", help="Task to execute")
    autogen_parser.add_argument("--config", help="Configuration file path")
    autogen_parser.add_argument(
        "--display",
        choices=["minimal", "detailed", "silent", "json"],
        default="detailed",
        help="Display mode for chat output"
    )
    autogen_parser.add_argument(
        "--inputs",
        help="Input string or JSON to seed the chat's initial state",
        default=None,
    )
    
    # Dynamically create one subcommand per workflow config
    for name, cfg in configs.items():
        run_p = sub.add_parser(
            name, 
            help=cfg.get("description", f"Run {name} workflow")
        )
        run_p.add_argument(
            "--inputs",
            help="Input string or JSON (overrides defaults)",
            default=None,
        )
        run_p.add_argument(
            "--goal",
            help="Goal for the workflow (for agent creation workflows)",
            default=None,
        )
        run_p.add_argument(
            "--display", 
            choices=["minimal", "detailed", "silent", "json"], 
            default="detailed",
            help="Display mode"
        )
        run_p.add_argument(
            "--mode",
            choices=["workflow", "autogen"],
            default="workflow",
            help="Whether to run as a LangGraph workflow or AutoGen chat"
        )
        run_p.add_argument(
            "--hitl-cli",
            action="store_true",
            help="Enable interactive HITL CLI for human decision points"
        )
    
    return parser
