from typing import Dict, Any, Optional, Callable
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.data.adapter_registry import AdapterRegistry
from core.tools.logging.core.decorators import log_tool_use
from core.tools.logging.core.manager import debug

class IOHandlerPlugin(NodeTypePlugin, UniversalUtilitiesMixin2):
    """I/O handling plugin - manages file/data reading and writing"""
    
    @property
    def name(self) -> str:
        return "io_handler"
    
    def __init__(self, config: WorkflowNode):
        # Get enabled handlers from config, or use all handlers if not specified
        enabled_handlers = config.config.get("enabled_handlers") if config.config else None
        self.registry = AdapterRegistry(enabled_handlers)
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function for I/O handling"""
        async def io_handler_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Handle input I/O
            io_handled_inputs = self._handle_input_io(state.get("inputs", {}))
            state["io_handled_inputs"] = io_handled_inputs
            
            # Return the state with I/O handled inputs
            return state
        
        return io_handler_function
    
    @log_task_use("io_handler")
    def collect_data(self, event_type: str, context: Dict[str, Any], result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Collect data and handle I/O operations"""
        data = {}
        
        debug.log("Processing I/O event", category="io_handler", 
                  event_type=event_type, context_keys=list(context.keys()))
        
        if event_type == "node_start":
            # Handle input I/O
            io_handled_inputs = self._handle_input_io(context.get("inputs", {}))
            data["io_handled_inputs"] = io_handled_inputs
            
            debug.log("Input I/O handled", category="io_handler", 
                      input_count=len(io_handled_inputs))
        
        elif event_type == "node_end":
            # Handle output I/O
            io_handled_outputs = self._handle_output_io(result or {})
            data["io_handled_outputs"] = io_handled_outputs
            
            debug.log("Output I/O handled", category="io_handler", 
                      output_count=len(io_handled_outputs))
        
        return data
    
    def _handle_input_io(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Handle input I/O operations (file reading, etc.)"""
        handled = {}
        file_operations = 0
        
        for key, value in inputs.items():
            if isinstance(value, str) and value.startswith("file://"):
                file_path = value[7:]  # Remove "file://" prefix
                handler = self.registry.get_handler(file_path)
                if handler:
                    handled[key] = handler.read(file_path)
                    file_operations += 1
                    debug.log("File read operation", category="io_handler", 
                              file_path=file_path, handler_type=type(handler).__name__)
                else:
                    handled[key] = value
                    debug.log("No handler found for file", category="io_handler", 
                              file_path=file_path)
            else:
                handled[key] = value
        
        if file_operations > 0:
            debug.log("Input I/O operations completed", category="io_handler", 
                      file_operations=file_operations, total_inputs=len(inputs))
        
        return handled
    
    def _handle_output_io(self, outputs: Dict[str, Any]) -> Dict[str, Any]:
        """Handle output I/O operations (file writing, etc.)"""
        handled = {}
        file_operations = 0
        
        for key, value in outputs.items():
            if isinstance(value, str) and value.startswith("file://"):
                file_path = value[7:]  # Remove "file://" prefix
                handler = self.registry.get_handler(file_path)
                if handler:
                    handler.write(file_path, outputs.get(f"{key}_content", ""))
                    handled[key] = value
                    file_operations += 1
                    debug.log("File write operation", category="io_handler", 
                              file_path=file_path, handler_type=type(handler).__name__)
                else:
                    handled[key] = value
                    debug.log("No handler found for file", category="io_handler", 
                              file_path=file_path)
            else:
                handled[key] = value
        
        if file_operations > 0:
            debug.log("Output I/O operations completed", category="io_handler", 
                      file_operations=file_operations, total_outputs=len(outputs))
        
        return handled
    
    def get_supported_extensions(self) -> list:
        """Get list of supported file extensions"""
        extensions = self.registry.get_supported_extensions()
        debug.log("Supported extensions retrieved", category="io_handler", 
                  extension_count=len(extensions), extensions=extensions)
        return extensions
    
    def is_supported(self, file_path: str) -> bool:
        """Check if file type is supported"""
        supported = self.registry.is_supported(file_path)
        debug.log("File support check", category="io_handler", 
                  file_path=file_path, supported=supported)
        return supported
