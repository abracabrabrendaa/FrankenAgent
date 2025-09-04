import os
from typing import Dict, Any
from datetime import datetime, timezone
from typing import Tuple
import re

CORE_GENERATED_AGENT_DIR = os.path.join("core", "agents", "generated")

# Ensure directory exists
os.makedirs(CORE_GENERATED_AGENT_DIR, exist_ok=True)

def clean_goal_for_header(goal: str) -> str:
    """Clean goal text to remove any refinement instructions for the header"""
    if not goal:
        return "N/A"
    
    # Remove any refinement text that might have been appended
    if "\n\nREFINEMENT" in goal:
        goal = goal.split("\n\nREFINEMENT")[0].strip()
    
    return goal

def build_agent_header(metadata: Dict[str, Any]) -> str:
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    goal = clean_goal_for_header(metadata.get('goal', 'N/A'))
    return f"""# ─────────────────────────────────────────────────────────────
# 🧠 Auto-generated Agent
# Name: {metadata.get('agent_name')}
# Version: {metadata.get('version')}
# Created: {created_at}
# Goal: {goal}
# DO NOT MODIFY THIS FILE MANUALLY — it may be overwritten
# ─────────────────────────────────────────────────────────────
"""

def resolve_unique_filename(base_name: str, directory: str) -> Tuple[str, str]:
    """
    Given a base_name like 'outreach_agent', returns a unique filename and semantic version.
    e.g., ('outreach_agent_v2.py', '1.0.0') if v1 already exists.
    """
    for i in range(1, 100):
        version = f"v{i}"
        semantic_version = f"{i}.0.0"  # Convert to semantic version for AgentMetadata
        filename = f"{base_name}_{version}.py"
        path = os.path.join(directory, filename)
        if not os.path.exists(path):
            return filename, semantic_version
    raise RuntimeError("Exceeded version attempts for unique agent filename.")

def write_agent_file(code: str, metadata: Dict[str, Any], agent_type: str = "core") -> str:
    """
    Writes the agent code to disk with a header and conflict-free filename.
    Updates metadata in-place with final version and filename.
    Returns full file path.
    
    Args:
        code: Agent code to write
        metadata: Agent metadata
        agent_type: "core" - determines file location (only "core" supported)
    """
    # Use the single generated directory
    target_dir = CORE_GENERATED_AGENT_DIR
    
    # Sanitize agent_name to a valid Python filename (lowercase, underscores, alphanumeric only)
    base_name = re.sub(r'[^a-zA-Z0-9]+', '_', metadata["agent_name"].strip().lower()).strip('_')
    # Remove any trailing version suffixes like _v1, _v2, or compounded repeats (_v1_v1...)
    # to avoid compounding versions on subsequent registrations.
    base_name = re.sub(r'(?:_v[0-9]+)+$', '', base_name)
    filename, version = resolve_unique_filename(base_name, target_dir)
    metadata["version"] = version
    metadata["filename"] = filename

    file_path = os.path.join(target_dir, filename)
    full_code = build_agent_header(metadata) + "\n\n" + code.strip()

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(full_code)

    return file_path
