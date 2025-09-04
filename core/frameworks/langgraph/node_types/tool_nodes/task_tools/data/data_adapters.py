from typing import Dict, Any, Optional, Callable
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.transformation_registry import DataTransformationRegistry
from core.tools.logging.core.manager import get_logger

class DataAdapterPlugin(NodeTypePlugin, UniversalUtilitiesMixin2):
    """Data transformation plugin - applies adapters to node inputs/outputs"""
    
    @property
    def name(self) -> str:
        return "data_adapter"
    
    def __init__(self, config: WorkflowNode):
        self.adapters = config.config.get("adapters", {}) if config.config else {}
        self.transformation_registry = self._load_transformation_registry()
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function for data transformation"""
        async def data_adapter_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Apply input adapters before passing data to node
            original_inputs = state.get("inputs", {})
            adapted_inputs = self._apply_input_adapters(original_inputs)
            state["adapted_inputs"] = adapted_inputs
            state["original_inputs"] = original_inputs
            
            # Return the state with adapted inputs
            return state
        
        return data_adapter_function
    
    @log_tool_use("data_adapter")
    def collect_data(self, event_type: str, context: Dict[str, Any], result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Collect data and apply adapters if this is a node_start event"""
        data = {}
        
        debug.log("Processing data adapter event", category="data_adapter", 
                  event_type=event_type, context_keys=list(context.keys()))
        
        if event_type == "node_start":
            # Apply input adapters before passing data to node
            original_inputs = context.get("inputs", {})
            adapted_inputs = self._apply_input_adapters(original_inputs)
            data["adapted_inputs"] = adapted_inputs
            data["original_inputs"] = original_inputs
            
            debug.log("Input adapters applied", category="data_adapter", 
                      original_inputs=len(original_inputs), adapted_inputs=len(adapted_inputs))
        
        return data
    
    def _apply_input_adapters(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Apply configured adapters to inputs"""
        adapted = {}
        adapter_applications = 0
        
        debug.log("Applying input adapters", category="data_adapter", 
                  input_count=len(inputs), adapter_count=len(self.adapters))
        
        for input_key, adapter_list in self.adapters.items():
            if input_key in inputs:
                value = inputs[input_key]
                original_value = value
                
                for adapter_name in adapter_list:
                    adapter_func = self.transformation_registry.get_transformation(adapter_name)
                    if adapter_func:
                        value = adapter_func(value)
                        adapter_applications += 1
                        debug.log("Adapter applied", category="data_adapter", 
                                  input_key=input_key, adapter_name=adapter_name,
                                  original_type=type(original_value).__name__,
                                  adapted_type=type(value).__name__)
                    else:
                        debug.log("Adapter not found", category="data_adapter", 
                                  adapter_name=adapter_name)
                
                adapted[input_key] = value
        
        debug.log("Input adapters completed", category="data_adapter", 
                  adapter_applications=adapter_applications, adapted_inputs=len(adapted))
        
        return adapted
    
    def _load_transformation_registry(self) -> DataTransformationRegistry:
        """Load transformation functions from registry"""
        # Get enabled transformations from config, or use all if not specified
        enabled_transformations = self.adapters.get("enabled_transformations", None)
        registry = DataTransformationRegistry(enabled_transformations)
        
        debug.log("Transformation registry loaded", category="data_adapter", 
                  enabled_transformations=enabled_transformations)
        
        return registry
