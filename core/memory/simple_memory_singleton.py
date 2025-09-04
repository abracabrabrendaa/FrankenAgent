from core.memory.enhanced_memory import EnhancedMemory

# Global singleton instance for backward compatibility
# This replaces the deprecated SimpleMemoryWithLearning
simple_memory = EnhancedMemory("global_system") 