#!/usr/bin/env python3
"""
Configuration management for the Whisper transcription pipeline.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PipelineConfig:
    """Configuration for the Whisper transcription pipeline."""
    model: str = "large-v3"           # faster-whisper model
    language: Optional[str] = "en"    # default to English to prevent multilingual hallucinations
    task: str = "transcribe"          # "transcribe" or "translate" (translate forces English output)
    chunk_sec: int = 600              # 10 minutes
    overlap_sec: int = 3              # modest overlap to prevent excessive duplicate windows
    diarize: bool = True
    min_speakers: Optional[int] = None
    max_speakers: Optional[int] = None
    compute_type: str = "float16"     # "float32" on CPU; adjust to your GPU RAM
    device: str = "cuda"              # "cpu" fallback if needed
    
    # Diarization smoothing parameters
    smoothing_window: float = 1.5     # seconds, sliding window for majority vote (increased from 1.2)
    min_turn_duration: float = 0.8    # seconds, minimum duration per speaker turn (decreased from 1.0)
    hysteresis: float = 0.3           # seconds, evidence needed before switching (decreased from 0.5)
    segment_gap: float = 1.0          # seconds between words to break segments (decreased from 1.8)
