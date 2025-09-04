#!/usr/bin/env python3
"""
Audio processing utilities for the Whisper transcription pipeline.
Handles FFmpeg operations, file format conversion, and audio slicing.
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Tuple


def ffprobe_duration(path: str) -> float:
    """Return media duration in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", path
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def slice_with_ffmpeg(src: str, out: str, start: float, dur: float):
    """Always re-encode to WAV for compatibility with Whisper."""
    print(f"[DEBUG] Slicing {src} from {start:.2f}s for {dur:.2f}s to {out}")
    
    # Always re-encode to WAV for Whisper compatibility
    print(f"[DEBUG] Re-encoding to WAV...")
    # CRITICAL: Put -ss AFTER -i for accurate re-encode seek
    proc = subprocess.run([
        "ffmpeg", "-y",
        "-accurate_seek",             # <- Input option (before -i)
        "-i", src,                     # <- AFTER -i for accurate re-encode
        "-ss", f"{start:.3f}",
        "-t", f"{dur:.3f}",
        "-ac", "1", "-ar", "16000",  # mono, 16kHz for Whisper
        "-f", "wav",  # force WAV format
        "-loglevel", "error",
        out
    ], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg slice failed: {proc.stderr.strip()}")
    print(f"[DEBUG] Re-encode successful")
    
    # Verify the output file
    if os.path.exists(out):
        size = os.path.getsize(out)
        print(f"[DEBUG] Output file created: {out} ({size} bytes)")
    else:
        print(f"[ERROR] Output file was not created: {out}")


def ensure_wav_for_diarization(src: str, work_dir: str) -> Tuple[str, bool]:
    """
    PyAnnote (torchaudio/soundfile backend) rejects containers like .mkv.
    Convert once to a temp wav (mono, 16kHz) for the global diarization pass.
    
    Args:
        src: Source audio file path
        work_dir: Working directory for temporary files
    
    Returns:
        Tuple[str, bool]: (wav_path, is_temp) - if input is already WAV, returns (src, False)
    """
    if src.lower().endswith('.wav'):
        print(f"[DEBUG] Input is already WAV, using directly: {src}")
        return src, False
    
    # Use organized temp directory instead of system temp
    tmpdir = os.path.join(work_dir, "temp_diarization")
    os.makedirs(tmpdir, exist_ok=True)
    wav = os.path.join(tmpdir, "full.wav")
    # Re-encode to a stable format PyAnnote loves
    proc = subprocess.run([
        "ffmpeg", "-y",
        "-vn",  # no video
        "-i", src,
        "-ac", "1", "-ar", "16000",
        "-loglevel", "error",
        wav
    ], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg diarization WAV conversion failed: {proc.stderr.strip()}")
    return wav, True


def setup_transcription_folders(file_path: str) -> Tuple[str, str, str]:
    """
    Set up organized folder structure for transcription.
    
    Args:
        file_path: Path to the input audio file
        
    Returns:
        Tuple[str, str, str]: (work_dir, output_dir, recording_name)
    """
    # Get recording name from file path
    recording_name = os.path.splitext(os.path.basename(file_path))[0]
    
    # Create organized folder structure using data/transcripts as base
    base_dir = "data/transcripts"
    work_dir = os.path.join(base_dir, "recordings", recording_name)
    output_dir = os.path.join(base_dir, "transcripts", recording_name)
    
    # Create directories
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"[DEBUG] Work directory: {work_dir}")
    print(f"[DEBUG] Output directory: {output_dir}")
    print(f"[DEBUG] Recording name: {recording_name}")
    
    return work_dir, output_dir, recording_name
