#!/usr/bin/env python3
"""
Unified CLI Runner V2 for MVP System

Simplified architecture using extracted utilities and unified WorkflowExecutor.
"""

import asyncio
import logging
import sys
from pathlib import Path

# 1) Load .env BEFORE any app imports
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# 2) Bootstrap logging system BEFORE importing workflow code
from core.tools.logging.core.bootstrap import bootstrap_logging
from core.tools.logging.core.manager import refresh_logging_config_for_startup

refresh_logging_config_for_startup()
bootstrap_logging()

# Import CLI utilities
from core.cli import (
    discover_workflow_configs,
    list_workflows_by_engine,
    create_argument_parser,
    run_workflow_unified,
    run_autogen_cli
)

# Locate config directory relative to repo root
BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config" / "workflows"


def handle_list_command(configs, config_dir):
    """Handle the list command to display available workflows"""
    print("📋 Available Workflow Configurations:")
    print("=" * 60)
    
    # Group workflows by engine for better organization
    engines = list_workflows_by_engine(configs, config_dir)
    
    # Display by engine
    for engine in sorted(engines.keys()):
        print(f"\n🔧 {engine.upper()} Workflows:")
        print("-" * 40)
        for name, cfg, path in sorted(engines[engine]):
            print(f"  • {name}")
            print(f"    Name: {cfg.get('name', name)}")
            print(f"    Description: {cfg.get('description', 'No description')}")
            print(f"    Version: {cfg.get('version', '1.0')}")
            print(f"    Config: {path}")
            print()


async def main():
    """Main CLI dispatcher - simplified architecture"""
    
    # Load workflow configurations
    configs = discover_workflow_configs(CONFIG_DIR)
    
    # Clean slate for CLI logging - ONLY when executed directly
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    
    # Create argument parser
    parser = create_argument_parser(configs, prog_name="workshop")
    args = parser.parse_args()
    
    # Dispatch to appropriate handler
    if args.cmd == "list":
        handle_list_command(configs, CONFIG_DIR)
        sys.exit(0)
    
    elif args.cmd == "autogen":
        await run_autogen_cli(args)
    
    else:
        # Must be one of our workflow configs
        if args.cmd not in configs:
            print(f"❌ Unknown command: {args.cmd}")
            sys.exit(1)
        
        data = configs[args.cmd]
        cfg = data['config']
        config_path = data['path']
        
        # Check if user wants autogen mode
        if args.mode == "autogen":
            # Treat this exactly like the `mvp autogen` command
            if args.inputs and str(args.inputs).strip():
                args.task = str(args.inputs)
            else:
                args.task = args.goal or "Complete the task"
            args.config = config_path
            await run_autogen_cli(args)
        else:
            # Use unified workflow execution for all engines
            await run_workflow_unified(args.cmd, cfg, args)


if __name__ == "__main__":
    asyncio.run(main())
