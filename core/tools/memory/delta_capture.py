from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
from core.memory.enhanced_memory import EnhancedMemory  

class DeltaType(Enum):
    """Types of deltas for classification"""
    FORMAT = "format"
    TONE = "tone" 
    CONTENT = "content"
    LOGIC = "logic"
    STYLE = "style"
    STRUCTURE = "structure"
    VALIDATION = "validation"
    GENERAL = "general"

class DeltaCapture:
    """Unified delta capture - records differences between before/after states with classification"""
    
    def __init__(self, memory_file: Optional[str] = None):
        """Initialize with optional memory file path"""
        if memory_file:
            self.memory = EnhancedMemory(memory_file)
        else:
            self.memory = EnhancedMemory(agent_id="delta_capture")
    
    def capture(self, before: Dict[str, Any], after: Dict[str, Any], 
                context: str, human_action: Optional[str] = None,
                delta_type: DeltaType = DeltaType.GENERAL,
                reasoning: Optional[str] = None) -> Dict[str, Any]:
        """Capture the delta between two states with optional classification"""
        
        delta_data = {
            "before": before,
            "after": after,
            "context": context,
            "human_action": human_action,
            "delta_type": delta_type.value,
            "reasoning": reasoning,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            self.memory.store("delta", delta_data)
        except Exception:
            # Silently fail if memory storage fails
            pass
        
        return delta_data
    
    def capture_qa_delta(self, before: Dict[str, Any], after: Dict[str, Any],
                         human_action: str, reasoning: str,
                         delta_type: DeltaType = DeltaType.GENERAL,
                         context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Capture a differential between QA result and human correction"""
        
        delta_data = {
            "before": before,
            "after": after,
            "human_action": human_action,
            "reasoning": reasoning,
            "delta_type": delta_type.value,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        
        # Store in memory for learning
        try:
            self.memory.store_learning(
                agent_name="QAAgent",
                iteration=1,
                feedback=reasoning,
                improvement=True,
                context=delta_data
            )
            
        except Exception:
            # Silently fail if memory storage fails
            pass
        
        return delta_data
    
    def get_recent_deltas(self, context: Optional[str] = None, limit: int = 10) -> list:
        """Get recent deltas, optionally filtered by context"""
        try:
            deltas = self.memory.search("delta")
            
            # Filter by context if specified
            if context:
                deltas = [d for d in deltas if d["data"].get("context") == context]
            
            return deltas[-limit:] if deltas else []
        except Exception:
            return []
    
    def get_deltas_by_type(self, delta_type: DeltaType, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent deltas filtered by type"""
        try:
            deltas = self.memory.search("delta")
            filtered_deltas = [d for d in deltas if d["data"].get("delta_type") == delta_type.value]
            return filtered_deltas[-limit:] if filtered_deltas else []
        except Exception:
            return [] 