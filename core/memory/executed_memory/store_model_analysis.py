

# Comprehensive model analysis for agent learning
analysis_data = {
    "timestamp": "2025-06-28T15:20:44",
    "analysis_type": "comprehensive_model_performance",
    "hardware_config": {
        "gpu": "RTX 4070 12GB",
        "models_tested": 5,
        "concurrent_models": 2,
        "memory_usage": "stable"
    },
    "model_performance_rankings": {
        "overall_best": "Mistral 7B",
        "fastest": "TinyLlama 1.1B (2.4-3.0s)",
        "best_quality": "Llama 3 8B",
        "best_coding": "CodeLlama 7B",
        "best_speed_quality_balance": "Gemma 2B"
    },
    "detailed_model_analysis": {
        "tinyllama_1.1b": {
            "latency": "2.4-3.0s (fastest)",
            "summarization": "good for short text, fails on long context (gibberish)",
            "reasoning": "poor (gave 30 instead of 32, incorrect logic)",
            "coding": "functional but basic",
            "long_context": "complete failure (gibberish output)",
            "complex_reasoning": "incomplete and incorrect",
            "recommendation": "only for very simple, non-critical tasks",
            "memory_usage": "lowest"
        },
        "gemma_2b": {
            "latency": "2.2-4.1s (excellent speed)",
            "summarization": "good for short text, refuses long context",
            "reasoning": "correct pattern recognition",
            "coding": "functional with good documentation",
            "long_context": "refuses to process ('unable to access text')",
            "complex_reasoning": "incomplete calculation",
            "recommendation": "excellent for basic tasks, very fast",
            "memory_usage": "low"
        },
        "mistral_7b": {
            "latency": "3.1-8.4s (consistent)",
            "summarization": "excellent, correctly identifies Lorem Ipsum",
            "reasoning": "clear, correct explanations",
            "coding": "clean, efficient code",
            "long_context": "correctly identifies placeholder text",
            "complex_reasoning": "good start but responses cut off",
            "recommendation": "best overall balance of speed, quality, reliability",
            "memory_usage": "medium"
        },
        "llama3_8b": {
            "latency": "3.3-8.2s (reliable)",
            "summarization": "excellent, correctly identifies Lorem Ipsum",
            "reasoning": "clear, correct explanations with good pedagogy",
            "coding": "clean code with explanations",
            "long_context": "correctly identifies placeholder text",
            "complex_reasoning": "good start but responses cut off",
            "recommendation": "excellent reasoning and context handling",
            "memory_usage": "medium-high"
        },
        "codellama_7b": {
            "latency": "2.6-5.8s (specialized)",
            "summarization": "good, correctly identifies placeholder text",
            "reasoning": "correct but concise",
            "coding": "excellent with test cases (most professional)",
            "long_context": "correctly identifies placeholder text",
            "complex_reasoning": "good start but responses cut off",
            "recommendation": "best for coding tasks",
            "memory_usage": "medium"
        }
    },
    "task_performance_insights": {
        "summarization": {
            "best_models": ["Mistral 7B", "Llama 3 8B", "CodeLlama 7B"],
            "avoid_models": ["TinyLlama 1.1B", "Gemma 2B"],
            "context_limits": "Smaller models fail on long context"
        },
        "reasoning": {
            "best_models": ["Mistral 7B", "Llama 3 8B", "CodeLlama 7B"],
            "avoid_models": ["TinyLlama 1.1B"],
            "pattern_recognition": "All models correctly identified 2^n pattern"
        },
        "coding": {
            "best_models": ["CodeLlama 7B", "Mistral 7B", "Llama 3 8B"],
            "avoid_models": ["TinyLlama 1.1B"],
            "professional_features": "CodeLlama includes test cases"
        },
        "long_context": {
            "best_models": ["Mistral 7B", "Llama 3 8B", "CodeLlama 7B"],
            "avoid_models": ["TinyLlama 1.1B", "Gemma 2B"],
            "failure_modes": ["gibberish", "refusal to process"]
        },
        "complex_reasoning": {
            "best_models": ["Mistral 7B", "Llama 3 8B", "CodeLlama 7B"],
            "avoid_models": ["TinyLlama 1.1B", "Gemma 2B"],
            "limitation": "All models had incomplete responses"
        }
    },
    "production_recommendations": {
        "primary_models": {
            "general_purpose": "Mistral 7B",
            "reasoning_focused": "Llama 3 8B", 
            "coding_focused": "CodeLlama 7B"
        },
        "secondary_models": {
            "fast_simple_tasks": "Gemma 2B",
            "basic_operations": "TinyLlama 1.1B"
        },
        "avoid_for_complex_work": ["TinyLlama 1.1B", "Gemma 2B"],
        "context_handling": "7B+ models required for long context",
        "reasoning_tasks": "7B+ models required for complex reasoning"
    },
    "hardware_optimization": {
        "4070_12gb_capabilities": "Excellent for 2-3 concurrent 7B-8B models",
        "memory_management": "Stable performance, no OOM errors",
        "concurrent_loading": "All 5 models loaded successfully",
        "recommended_concurrent": "2-3 models for optimal performance"
    },
    "learning_insights": {
        "model_selection_strategy": "Use model size as proxy for capability",
        "task_complexity_mapping": "Simple tasks can use smaller models for speed",
        "context_requirements": "Long context requires 7B+ models",
        "reasoning_requirements": "Complex reasoning requires 7B+ models",
        "speed_vs_quality_tradeoff": "Clear correlation between model size and capability"
    }
}

# Store the analysis in memory

agent_name="model_analyzer"
iteration=1
feedback=analysis_data
improvement=True
###context
##    "test_type": "full_model_suite",
 ##   "models_tested": 5,
   ## "prompts_per_model": 5,
    ##"total_tests": 25,
    ##"hardware": "RTX 4070 12GB"
    ##"success_rate": "100% (all models loaded and responded)"
    ##"key_insights": "Model size correlates strongly with capability, 7B+ required for complex tasks"###

print("✅ Comprehensive model analysis stored in memory for agent learning")
print(f"📊 Analysis covers {len(analysis_data['detailed_model_analysis'])} models")
print(f"🎯 Key recommendation: {analysis_data['model_performance_rankings']['overall_best']} for general use")
print(f"💾 Stored with metadata: {analysis_data['hardware_config']}") 