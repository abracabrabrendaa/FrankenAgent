#!/usr/bin/env python3
"""
Whisper + PyAnnote Transcription Tool Builder
Workflow integration tool that uses the modular pipeline for transcription and diarization.
Returns clean JSON with text, language, segments (speaker-tagged words), and speakers list
"""

from __future__ import annotations

import os
import torch
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Import our modular pipeline
from core.tools.transcription.whisper_pipeline.pipeline import transcribe_long_audio
from core.tools.transcription.whisper_pipeline.config import PipelineConfig

# Workflow integration imports
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)

load_dotenv()

# ---------- Utility: device / env ----------
def _get_device() -> str:
    """Prefer CUDA if available; Whisper benefits a lot from GPU"""
    return "cuda" if torch.cuda.is_available() else "cpu"

def _get_gpu_info() -> Dict[str, Any]:
    """Get detailed GPU information for optimization"""
    if not torch.cuda.is_available():
        return {"available": False, "memory_gb": 0, "name": "CPU"}
    
    device = torch.cuda.current_device()
    props = torch.cuda.get_device_properties(device)
    memory_gb = props.total_memory / 1024**3
    
    return {
        "available": True,
        "device": device,
        "memory_gb": memory_gb,
        "name": props.name,
        "compute_capability": f"{props.major}.{props.minor}"
    }

def _optimize_model_for_gpu(model_name: str, gpu_info: Dict[str, Any]) -> str:
    """Optimize model selection based on GPU capabilities"""
    if not gpu_info["available"]:
        # CPU fallback - use smaller models
        if model_name in ["large-v3", "large-v2", "large"]:
            print(f"⚠️  GPU not available, downgrading from {model_name} to medium for CPU")
            return "medium"
        return model_name
    
    memory_gb = gpu_info["memory_gb"]
    
    # Memory-based model optimization
    if model_name == "large-v3" and memory_gb < 8:
        print(f"⚠️  GPU memory ({memory_gb:.1f}GB) may be insufficient for large-v3, consider medium")
    elif model_name == "large" and memory_gb < 4:
        print(f"⚠️  GPU memory ({memory_gb:.1f}GB) may be insufficient for large, consider medium")
    elif model_name == "medium" and memory_gb < 2:
        print(f"⚠️  GPU memory ({memory_gb:.1f}GB) may be insufficient for medium, consider small")
    
    return model_name

# ---------- Input contract ----------
@dataclass
class WhisperInput:
    file_path: str
    model: str = "large-v3"        # whisper model id (use small/medium for CPU)
    language: Optional[str] = "en"    # default to English to prevent multilingual hallucinations
    task: str = "transcribe"       # "transcribe" or "translate" (translate forces English output)
    diarize: bool = True
    min_speakers: Optional[int] = None
    max_speakers: Optional[int] = None
    save_rttm: bool = False        # save diarization results in RTTM format
    rttm_output_path: Optional[str] = None  # custom path for RTTM file

# ---------- Core tool builder ----------
def build_whisper_transcribe_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the Whisper + PyAnnote transcription tool callable"""
    
    # Capture per-tool config here
    default_model = config.get("default_model", "large-v3")
    default_diarize = bool(config.get("default_diarize", True))
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Whisper + PyAnnote transcription tool execution using modular pipeline"""
        thread_id = ctx["thread_id"]
        inputs = ctx.get("inputs", {})
        
        # 1) Parse + defaults
        cfg = WhisperInput(
            file_path=inputs["file_path"],
            model=inputs.get("model", default_model),
            language=inputs.get("language", "en"),  # default to English
            task=inputs.get("task", "transcribe"),  # default to transcribe
            diarize=bool(inputs.get("diarize", default_diarize)),
            min_speakers=inputs.get("min_speakers"),
            max_speakers=inputs.get("max_speakers"),
            save_rttm=inputs.get("save_rttm", False),
            rttm_output_path=inputs.get("rttm_output_path")
        )
        
        device = _get_device()
        gpu_info = _get_gpu_info()
        
        # Optimize model selection based on GPU capabilities
        optimized_model = _optimize_model_for_gpu(cfg.model, gpu_info)
        if optimized_model != cfg.model:
            print(f"🔄 Using optimized model: {optimized_model} (requested: {cfg.model})")
            cfg.model = optimized_model

        # 2) Convert to PipelineConfig and use modular pipeline
        pipeline_config = PipelineConfig(
            model=cfg.model,
            language=cfg.language,
            task=cfg.task,
            diarize=cfg.diarize,
            min_speakers=cfg.min_speakers,
            max_speakers=cfg.max_speakers,
            device=device,
            # Use optimized compute type based on GPU memory
            compute_type="float16" if device == "cuda" and gpu_info.get("memory_gb", 0) < 4 else "float32"
        )
        
        print(f"🚀 Starting transcription with modular pipeline...")
        print(f"📁 File: {cfg.file_path}")
        print(f"🤖 Model: {pipeline_config.model}")
        print(f"🎯 Device: {pipeline_config.device}")
        print(f"👥 Diarize: {pipeline_config.diarize}")
        
        # 3) Use the modular pipeline
        try:
            result = transcribe_long_audio(cfg.file_path, pipeline_config)
            
            # 4) Handle RTTM export if requested (pipeline doesn't handle this yet)
            if cfg.save_rttm and result.get("ok") and result.get("segments"):
                rttm_path = cfg.rttm_output_path or f"{cfg.file_path}.rttm"
                try:
                    _export_rttm(result["segments"], rttm_path)
                    print(f"✅ RTTM saved to: {rttm_path}")
                except Exception as e:
                    print(f"⚠️  Warning: Failed to save RTTM: {e}")
            
            # 5) Clean up GPU memory if using CUDA
            if device == "cuda":
                try:
                    torch.cuda.empty_cache()
                    print("🧹 GPU memory cleaned up")
                except Exception as e:
                    print(f"⚠️  GPU cleanup warning: {e}")
            
            # 6) Return in workflow format
            return {
                "outputs": {
                    "ok": result.get("ok", True),
                    "model": result.get("model", cfg.model),
                    "device": result.get("device", device),
                    "gpu_info": gpu_info if device == "cuda" else None,
                    "language": result.get("language"),
                    "text": result.get("text", "").strip(),
                    "speakers": result.get("speakers", []),
                    "segments": result.get("segments", []),
                    "paragraphs": result.get("paragraphs", []),  # Additional structured output
                    "raw_speakers": result.get("raw_speakers", [])  # Raw diarization labels
                }
            }
            
        except Exception as e:
            print(f"❌ Transcription failed: {e}")
            import traceback
            traceback.print_exc()
            
            # Return error in workflow format
            return {
                "outputs": {
                    "ok": False,
                    "error": str(e),
                    "model": cfg.model,
                    "device": device,
                    "gpu_info": gpu_info if device == "cuda" else None,
                    "language": "unknown",
                    "text": "",
                    "speakers": [],
                    "segments": []
                }
            }
    
    return run

def _export_rttm(segments: List[Dict[str, Any]], rttm_path: str):
    """
    Export segments to RTTM format for diarization results.
    
    Args:
        segments: List of segments with speaker information
        rttm_path: Path to save the RTTM file
    """
    with open(rttm_path, "w") as f:
        for segment in segments:
            # Extract speaker from words if available
            speaker = None
            for word in segment.get("words", []):
                if word.get("speaker") and word.get("speaker") != "UNKNOWN":
                    speaker = word["speaker"]
                    break
            
            if speaker:
                # RTTM format: SPEAKER file 1 start_time duration <NA> <NA> speaker_id <NA> <NA>
                start_time = segment.get("start", 0.0)
                duration = segment.get("end", 0.0) - start_time
                f.write(f"SPEAKER file 1 {start_time:.3f} {duration:.3f} <NA> <NA> {speaker} <NA> <NA>\n")

# Module-level registration (executes on import)
get_workflow_task_registry().register("whisper_transcribe_diarize", build_whisper_transcribe_tool)
