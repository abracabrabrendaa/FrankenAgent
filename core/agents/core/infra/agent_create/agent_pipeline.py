from typing import Dict, Any
from pathlib import Path
from core.agents.core.infra.agent_create.agent_writer import write_agent_file
from core.config.global_agent_config import get_global_config

def register_generated_agent(code: str, metadata: Dict[str, Any], agent_type: str = "core") -> str:
    """
    Post-QA pipeline:
    - Writes agent file to disk with header and version-safe filename
    - Updates global_agents.json configuration
    - No registry registration needed (current system uses lazy loading)

    Args:
        code: Agent code to write
        metadata: Agent metadata
        agent_type: "core" - determines BaseAgent inheritance and file location

    Returns full file path of the written agent.
    """

    # Step 1: Write file to disk (adds header, resolves version)
    file_path = write_agent_file(code, metadata, agent_type)
    # Use the versioned filename stem as the canonical agent name
    canonical_name = Path(file_path).stem
    metadata["agent_name"] = canonical_name
    metadata.setdefault("tools", [])
    
    # Step 2: Add to global_agents.json configuration
    # The current system uses lazy loading via thread registry, so we just need to
    # ensure the agent is discoverable by the agent service
    global_config = get_global_config()
    agent_name = metadata["agent_name"]
    
    # Add to generated section with default config
    if "generated" not in global_config.config:
        global_config.config["generated"] = {}
    
    global_config.config["generated"][agent_name] = {
        "config_type": "default"  # Use default LLM config
    }
    
    # Save the updated configuration
    global_config._save_config()

    return file_path


