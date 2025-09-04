from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from pathlib import Path
import json
from pydantic import ConfigDict
from pydantic.dataclasses import dataclass as pydantic_dataclass
from core.engines import EngineRegistry

@dataclass
class WorkflowNode:
    name: str
    agent: Optional[Dict[str, Any]] = None  # Agent config dict or None for non-agent nodes
    tool: Optional[str] = None   # Tool name for tool nodes (legacy)
    task: Optional[str] = None   # Task name for task nodes (new)
    inputs: Optional[List[str]] = None
    outputs: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None
    node_type: Optional[str] = None  # "agent", "router", "hitl", "tool", "task"
    input_mapping: Optional[Dict[str, str]] = None  # Input mapping for nested state access
    postprocess: Optional[Dict[str, Any]] = None  # Postprocess configuration for fan-out
    hitl: Optional[Dict[str, Any]] = None  # HITL configuration for this specific node
    effects: Optional[List[Dict[str, Any]]] = None  # Effects configuration for parallel execution
    
    def __post_init__(self):
        if self.inputs is None:
            self.inputs = []
        if self.outputs is None:
            self.outputs = []
        # Infer node_type if not specified (backward compatibility)
        if self.node_type is None:
            if self.agent is not None:
                self.node_type = "agent"
            elif self.tool is not None:
                self.node_type = "tool"
            elif self.task is not None:
                self.node_type = "task"
            else:
                self.node_type = "router"  # Default for non-agent nodes

@dataclass
class WorkflowEdge:
    from_node: str
    to_node: str
    condition: Optional[str] = None

@pydantic_dataclass(config=ConfigDict(arbitrary_types_allowed=True))
class WorkflowConfig:
    name: str
    nodes: Optional[List[WorkflowNode]] = None  # Optional for AutoGen workflows
    edges: Optional[List[WorkflowEdge]] = None  # Optional for AutoGen workflows
    version: int = 1  # Schema versioning
    engine: str = "langgraph"  # Engine selection (validated in __post_init__)
    pattern: Optional[str] = None  # For AutoGen workflows
    description: Optional[str] = None
    refinement: Optional[Dict[str, Any]] = None
    max_iterations: Optional[int] = 5
    agents: Optional[Dict[str, Any]] = None  # Workflow-level agent configuration
    tools: Optional[Dict[str, Any]] = None   # Workflow-level tool configuration
    hitl: Optional[Dict[str, Any]] = None    # Workflow-level HITL configuration
    router: Optional[Dict[str, Any]] = None  # Workflow-level router configuration
    finalize: Optional[Dict[str, Any]] = None  # Workflow-level finalize configuration
    
    def __post_init__(self):
        """Validate engine-specific requirements using EngineRegistry"""
        # Initialize engine registry
        engine_registry = EngineRegistry()
        
        # Validate engine exists
        if self.engine not in engine_registry.list_engines():
            available_engines = ", ".join(engine_registry.list_engines())
            raise ValueError(f"Invalid engine '{self.engine}'. Available engines: {available_engines}")
        
        # Convert config to dict for validation
        config_dict = {
            "name": self.name,
            "engine": self.engine,
            "pattern": self.pattern,
            "nodes": self.nodes,
            "edges": self.edges,
            "agents": self.agents,
            "max_iterations": self.max_iterations,
            "description": self.description,
            "version": self.version,
            "refinement": self.refinement,
            "tools": self.tools,
            "hitl": self.hitl,
            "router": self.router,
            "finalize": self.finalize
        }
        
        # Use engine registry for validation
        validation_errors = engine_registry.validate_workflow(self.engine, config_dict)
        if validation_errors:
            error_messages = "\n".join(f"- {error}" for error in validation_errors)
            raise ValueError(f"Workflow validation failed for engine '{self.engine}':\n{error_messages}")
    
    def iter_nodes(self):
        """Null-safe iterator for nodes"""
        return iter(self.nodes or [])
    
    def iter_edges(self):
        """Null-safe iterator for edges"""
        return iter(self.edges or [])
    
    def get_node(self, node_name: str) -> Optional[WorkflowNode]:
        """Get a specific node by name"""
        for node in self.iter_nodes():
            if node.name == node_name:
                return node
        return None
    
    def get_hitl_config(self, node_name: str, state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Get HITL config using rules resolver instead of hardcoded logic.
        """
        from core.frameworks.langgraph.hitl.misc.rules_resolver import resolve_hitl_config_via_rules
        from dataclasses import asdict
        
        # Convert self to dict for rules processing
        workflow_cfg = {
            "hitl": self.hitl,
            "nodes": [asdict(node) for node in (self.nodes or [])]
        }
        
        return resolve_hitl_config_via_rules(node_name, state or {}, workflow_cfg)

class WorkflowConfigLoader:
    """Load workflow configurations from JSON files using engine-aware parsing"""
    
    def __init__(self, config_dir: str = "config/workflows"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.engine_registry = EngineRegistry()
    
    def load_workflow(self, workflow_name: str) -> WorkflowConfig:
        """Load a workflow configuration from JSON with engine-aware parsing"""
        # First try the old flat structure for backward compatibility
        config_file = self.config_dir / f"{workflow_name}.json"
        
        if not config_file.exists():
            # If not found, search recursively in subdirectories
            found_files = list(self.config_dir.rglob(f"{workflow_name}.json"))
            if found_files:
                config_file = found_files[0]  # Use the first match
            else:
                raise FileNotFoundError(f"Workflow config not found: {workflow_name}.json (searched in {self.config_dir} and subdirectories)")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Get engine configuration to determine parsing strategy
        engine = data.get("engine", "langgraph")
        engine_config = self.engine_registry.get_engine(engine)
        
        # Parse nodes and edges based on engine configuration
        nodes = None
        edges = None
        
        # Check if this engine supports nodes/edges
        field_rules = engine_config.field_rules or {}
        supports_nodes = any(f["field"] == "nodes" for f in field_rules.get("required_fields", []))
        supports_edges = any(f["field"] == "edges" for f in field_rules.get("optional_fields", []))
        
        if supports_nodes and "nodes" in data:
            nodes = []
            for node_data in data["nodes"]:
                nodes.append(WorkflowNode(
                    name=node_data["name"],
                    agent=node_data.get("agent"),
                    tool=node_data.get("tool"),
                    task=node_data.get("task"),
                    inputs=node_data.get("inputs", []),
                    outputs=node_data.get("outputs", []),
                    config=node_data.get("config", {}),
                    node_type=node_data.get("node_type"),
                    input_mapping=node_data.get("input_mapping"),
                    postprocess=node_data.get("postprocess"),
                    hitl=node_data.get("hitl"),
                    effects=node_data.get("effects")
                ))
        
        if supports_edges and "edges" in data:
            edges = []
            for edge_data in data["edges"]:
                edges.append(WorkflowEdge(
                    from_node=edge_data.get("from_node", edge_data.get("from")),
                    to_node=edge_data.get("to_node", edge_data.get("to")),
                    condition=edge_data.get("condition")
                ))
        
        return WorkflowConfig(
            name=data["name"],
            nodes=nodes,
            edges=edges,
            version=data.get("version", 1),
            engine=data.get("engine", "langgraph"),
            pattern=data.get("pattern"),
            description=data.get("description"),
            refinement=data.get("refinement", {}),
            max_iterations=data.get("max_iterations", 5),
            agents=data.get("agents", None),
            tools=data.get("tools", None),
            hitl=data.get("hitl", None),
            router=data.get("router", None),
            finalize=data.get("finalize", None)
        )
    
    def save_workflow(self, config: WorkflowConfig):
        """Save a workflow configuration to JSON using engine-aware serialization"""
        config_file = self.config_dir / f"{config.name}.json"
        
        # Get engine configuration to determine serialization strategy
        engine_config = self.engine_registry.get_engine(config.engine)
        
        # Start with common fields
        data = {
            "name": config.name,
            "version": config.version,
            "engine": config.engine,
        }
        
        # Add optional fields only if they have values
        field_rules = engine_config.field_rules or {}
        optional_fields = field_rules.get("optional_fields", [])
        for field_rule in optional_fields:
            field_name = field_rule["field"]
            field_value = getattr(config, field_name, None)
            if field_value:
                data[field_name] = field_value
        
        # Add required fields (should always be present after validation)
        required_fields = field_rules.get("required_fields", [])
        for field_rule in required_fields:
            field_name = field_rule["field"]
            field_value = getattr(config, field_name, None)
            if field_value is not None:
                data[field_name] = field_value
        
        # Serialize nodes and edges if engine supports them
        supports_nodes = any(f["field"] == "nodes" for f in field_rules.get("required_fields", []))
        supports_edges = any(f["field"] == "edges" for f in field_rules.get("optional_fields", []))
        
        if supports_nodes and config.nodes:
            data["nodes"] = [
                {
                    "name": node.name,
                    "agent": node.agent,
                    "tool": node.tool,
                    "task": node.task,
                    "inputs": node.inputs,
                    "outputs": node.outputs,
                    "config": node.config or {},
                    "node_type": node.node_type,
                    "input_mapping": node.input_mapping,
                    "hitl": node.hitl,
                    "effects": node.effects
                }
                for node in config.nodes
            ]
        
        if supports_edges and config.edges:
            data["edges"] = [
                {
                    "from_node": edge.from_node,
                    "to_node": edge.to_node,
                    "condition": edge.condition
                }
                for edge in config.edges
            ]
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2) 