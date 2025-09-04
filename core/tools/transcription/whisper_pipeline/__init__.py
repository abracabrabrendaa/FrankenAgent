#!/usr/bin/env python3
"""
Whisper transcription pipeline package.
"""

from .config import PipelineConfig
from .whisper_pipeline import transcribe_long_audio

__all__ = ['PipelineConfig', 'transcribe_long_audio']

# Lazy import for the new pipeline to avoid module conflicts
def get_transcribe_long_audio_v2():
    """Get the new modular pipeline function (lazy import)"""
    from .pipeline import transcribe_long_audio as transcribe_long_audio_v2
    return transcribe_long_audio_v2
