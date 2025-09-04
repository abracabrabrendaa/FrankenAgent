#!/usr/bin/env python3
"""
Model management utilities for the Whisper transcription pipeline.
Handles model caching, CUDA setup, and device management.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any

# ---------- Model cache to prevent GPU object lifecycle issues ----------
_MODEL_CACHE = {}


def get_whisper_model(cfg):
    """Get cached WhisperModel instance to prevent GPU object destruction at function exit."""
    key = (cfg.model, cfg.device, "int8_float16" if cfg.device == "cuda" else cfg.compute_type)
    mdl = _MODEL_CACHE.get(key)
    if mdl is None:
        from faster_whisper import WhisperModel
        mdl = WhisperModel(
            cfg.model,
            device=cfg.device,
            compute_type=key[2],
            device_index=0,
        )
        _MODEL_CACHE[key] = mdl
    return mdl


def prepare_nvidia_dlls_for_ctranslate2():
    """Expose CUDA/cuDNN/cuBLAS DLLs from pip-installed NVIDIA wheels."""
    venv = Path(sys.prefix)
    nvidia_root = venv / r"Lib\site-packages\nvidia"
    dll_dirs = [
        nvidia_root / "cudnn" / "bin",        # cudnn_ops_infer64_8.dll
        nvidia_root / "cublas" / "bin",       # cublas64_12.dll, etc.
        nvidia_root / "cuda_nvrtc" / "bin",   # nvrtc64_*.dll
    ]
    prepend = ";".join(str(d) for d in dll_dirs if d.exists())
    if prepend:
        os.environ["PATH"] = prepend + ";" + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        for d in dll_dirs:
            if d.exists():
                os.add_dll_directory(str(d))


def prepare_cuda_for_pyannote():
    """Best-effort: expose cuDNN/cuBLAS from venv's site-packages\\nvidia\\*\\bin."""
    venv = Path(sys.prefix)
    nvidia_root = venv / r"Lib\site-packages\nvidia"
    dll_dirs = [
        nvidia_root / "cudnn" / "bin",
        nvidia_root / "cuda_nvrtc" / "bin",
        nvidia_root / "cublas" / "bin",
    ]
    prepend = ";".join(str(d) for d in dll_dirs if d.exists())
    if prepend:
        os.environ["PATH"] = prepend + ";" + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        for d in dll_dirs:
            if d.exists():
                os.add_dll_directory(str(d))


def log_gpu_memory():
    """Log current GPU memory usage if CUDA is available."""
    try:
        import torch
        if torch.cuda.is_available():
            free, total = torch.cuda.mem_get_info()
            print(f"[WHISPER] pre-load VRAM free={free/1e9:.2f}GB / total={total/1e9:.2f}GB", flush=True)
    except Exception:
        pass
