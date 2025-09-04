#!/usr/bin/env python3
"""
Refactored Whisper transcription pipeline - modular version.
This is the new clean pipeline that uses separate utility modules.
"""

from __future__ import annotations
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from dotenv import load_dotenv

# Import our modular utilities
from .config import PipelineConfig
from .audio_utils import (
    ffprobe_duration, 
    slice_with_ffmpeg, 
    ensure_wav_for_diarization, 
    setup_transcription_folders
)
from .model_manager import (
    get_whisper_model, 
    prepare_nvidia_dlls_for_ctranslate2, 
    log_gpu_memory
)
from .diarization import run_diarization
from .alignment import align_words_with_speakers
from .text_processing import (
    paragraphize, 
    deduplicate_words, 
    normalize_segments, 
    collect_speakers, 
    create_basic_segments
)
from .export_utils import export_json, export_sidecar_files

load_dotenv()

# 🛡️ Safety mode: set ASR_SAFE_MODE=0 to disable safety checks (for CI only)
SAFE_MODE = os.getenv("ASR_SAFE_MODE", "1") == "1"


def transcribe_long_audio(file_path: str, cfg: PipelineConfig) -> Dict[str, Any]:
    """
    Main transcription pipeline function - refactored modular version.
    
    Args:
        file_path: Path to the audio file to transcribe
        cfg: Pipeline configuration
        
    Returns:
        Dict containing transcription results
    """
    print(f"[DEBUG] Starting transcription of {file_path}")
    print(f"[DEBUG] Config: model={cfg.model}, device={cfg.device}, chunk_sec={cfg.chunk_sec}")
    print(f"[DEBUG] Safety mode: {SAFE_MODE} (set ASR_SAFE_MODE=0 to disable)")
    print(f"[DEBUG] CWD={os.getcwd()} IN={os.path.abspath(file_path)}")

    # Set up organized folder structure
    work_dir, output_dir, recording_name = setup_transcription_folders(file_path)

    # 0) GLOBAL DIARIZATION FIRST (GPU empty here)
    diar = None
    if cfg.diarize:
        print("[DEBUG] Starting diarization FIRST (before Whisper)...")
        print(f"[DEBUG] Diarization config: device={cfg.device}, min_speakers={cfg.min_speakers}, max_speakers={cfg.max_speakers}")
        try:
            # Convert container (mkv/mp4) to wav for torchaudio/soundfile
            print("[DEBUG] Converting to WAV for diarization...")
            diar_src, diar_is_temp = ensure_wav_for_diarization(file_path, work_dir)
            print(f"[DEBUG] WAV file created: {diar_src} (is_temp: {diar_is_temp})")

            # Determine diarization device independently
            diar_dev = os.getenv("DIAR_DEVICE", cfg.device).lower()
            use_cuda = (diar_dev == "cuda")
            print(f"[DEBUG] Diarization device: {diar_dev} (CUDA: {use_cuda})")

            # Run diarization
            diar = run_diarization(
                diar_src,
                use_cuda=use_cuda,
                min_spk=cfg.min_speakers,
                max_spk=cfg.max_speakers
            )

            # Cleanup diarization temp if needed
            if diar_is_temp and SAFE_MODE:
                _cleanup_diarization_temp(diar_src)
                
        except Exception as e:
            print(f"[ERROR] Diarization failed: {e}")
            import traceback
            traceback.print_exc()
            # Continue without diarization
            diar = None

    # 1) Load Whisper model (GPU is clean after diarization)
    print("[DEBUG] Loading Whisper model...")
    
    # Prepare NVIDIA DLLs for CTranslate2 (Whisper needs cuDNN/cuBLAS)
    prepare_nvidia_dlls_for_ctranslate2()
    os.environ.setdefault("CT2_VERBOSE", "1")
    
    if cfg.device == "cuda":
        log_gpu_memory()
    
    # Use cached model to prevent GPU object lifecycle issues
    model = get_whisper_model(cfg)
    print(f"[DEBUG] Model loaded (cached): {cfg.model} on {cfg.device}")

    # 2) Chunk plan
    print("[DEBUG] Getting audio duration...")
    total = ffprobe_duration(file_path)
    print(f"[DEBUG] Total duration: {total:.2f} seconds")
    
    chunk = max(60, cfg.chunk_sec)  # never < 60s
    ovlp = max(2, min(cfg.overlap_sec, int(chunk * 0.1)))  # cap overlap ~10% of chunk, min 2s
    windows: List[Tuple[float, float]] = []
    t = 0.0
    while t < total:
        end = min(total, t + chunk)
        windows.append((t, end))
        t = end - ovlp if end < total else end
    
    print(f"[DEBUG] Created {len(windows)} chunks: {windows}")

    # 3) Temp dir for slices (use organized work directory)
    tmpdir = os.path.join(work_dir, "temp_chunks")
    os.makedirs(tmpdir, exist_ok=True)
    print(f"[DEBUG] Using temp dir: {tmpdir}")

    merged_words: List[Dict[str, Any]] = []
    merged_text_parts: List[str] = []
    language: Optional[str] = None

    try:
        print(f"[DEBUG] Starting chunk processing loop for {len(windows)} chunks")
        for idx, (start, end) in enumerate(windows):
            print(f"[DEBUG] Processing chunk {idx+1}/{len(windows)}: {start:.2f}s - {end:.2f}s")
            seg_dur = end - start
            seg_path = os.path.join(tmpdir, f"chunk_{idx:04d}.wav")
            
            print(f"[DEBUG] Slicing audio to {seg_path}...")
            slice_with_ffmpeg(file_path, seg_path, start, seg_dur)
            
            # Check if slice file exists and has content
            if not os.path.exists(seg_path):
                print(f"[ERROR] Slice file {seg_path} was not created!")
                continue
                
            slice_size = os.path.getsize(seg_path)
            print(f"[DEBUG] Slice file size: {slice_size} bytes")
            
            if slice_size < 1024:
                raise RuntimeError(f"Slice {seg_path} too small ({slice_size} bytes)")

            # Transcribe this slice
            print(f"[DEBUG] Transcribing slice {idx+1}...")
            try:
                # Hardened decoding to prevent multilingual drift and cut non-speech
                segments, info = model.transcribe(
                    seg_path,
                    task=cfg.task,                 # "transcribe" or "translate" to force English output regardless of spoken language
                    language=cfg.language or "en", # lock to English unless explicitly overridden
                    word_timestamps=True,

                    # ↓ Reduce hallucinations from noise/silence
                    vad_filter=True,               # Silero VAD gate before decoding
                    vad_parameters={
                        "min_speech_duration_ms": 250,
                        "max_speech_duration_s": 12,
                        "speech_pad_ms": 200
                    },

                    # ↓ Make decoding conservative and stable
                    temperature=0.0,               # no sampling
                    beam_size=5,                   # small beam, stable
                    condition_on_previous_text=False, # prevent error carryover across long audio

                    # ↓ Bias the model toward English business talk (optional but helpful)
                    initial_prompt="This is an English business interview transcript."
                    # (keep default suppress_tokens; it already blocks music/NOISE tokens)
                )
                print(f"[DEBUG] Transcription completed for chunk {idx+1}")
                print(f"[DEBUG] Language detected: {getattr(info, 'language', 'unknown')}")
                
                # Convert generator to list for debugging
                segments_list = list(segments)
                print(f"[DEBUG] Got {len(segments_list)} segments in chunk {idx+1}")
                
                if language is None:
                    language = getattr(info, "language", None) or "unknown"
                    print(f"[DEBUG] Detected language: {language}")

                # Gather words, shifting by +start
                seg_text = []
                chunk_words = 0
                
                # TRUST THE LEFT CHUNK: skip early part of every chunk except the first
                skip_left = cfg.overlap_sec * 0.6  # keep 40% of overlap from previous chunk
                left_guard = start + skip_left if start > 0 else -1.0
                
                for s in segments_list:
                    # Safe print - truncate if too long and handle Unicode
                    safe_text = str(s.text)[:100] + "..." if len(str(s.text)) > 100 else str(s.text)
                    seg_text.append(s.text)
                    print(f"[DEBUG] Segment text: '{safe_text}'")
                    
                    words = getattr(s, "words", None)
                    if words is not None:
                        word_list = list(words)  # Convert generator to list
                        print(f"[DEBUG] Segment has {len(word_list)} words")
                        for w in word_list:
                            if w.start is None or w.end is None:
                                print(f"[DEBUG] Skipping word with None timestamps")
                                continue
                            
                            # shift to global time
                            gs = float(w.start) + start
                            ge = float(w.end) + start
                            
                            # TRUST THE LEFT CHUNK: drop words in the "left_guard" region
                            if gs < left_guard:
                                print(f"[DEBUG] Skipping word '{w.word}' at {gs:.2f}s (before left_guard {left_guard:.2f}s)")
                                continue
                            
                            merged_words.append({
                                "word": w.word,
                                "start": gs,
                                "end": ge
                            })
                            chunk_words += 1
                    else:
                        print(f"[DEBUG] Segment has no words attribute")
                
                print(f"[DEBUG] Chunk {idx+1}: {chunk_words} words, text length: {len(' '.join(seg_text))}")
                merged_text_parts.append(" ".join(seg_text).strip())
                
            except Exception as e:
                print(f"[ERROR] Transcription failed for chunk {idx+1}: {e}")
                import traceback
                traceback.print_exc()
                continue

        print(f"[DEBUG] All chunks processed. Total words: {len(merged_words)}")
        print(f"[DEBUG] Text parts: {len(merged_text_parts)} chunks; total chars={sum(len(t) for t in merged_text_parts)}")

        if not merged_words:
            print("[ERROR] No words were transcribed from any chunk!")
            return {
                "ok": False,
                "error": "No transcription output from any chunk",
                "model": cfg.model,
                "device": cfg.device,
                "language": "unknown",
                "text": "",
                "speakers": [],
                "segments": []
            }

        # 4) Deduplication
        deduped = deduplicate_words(merged_words)

        # 5) Align words with diarization results (if any)
        if diar is not None:
            print("[DEBUG] Starting word alignment with diarization...")
            print(f"[DEBUG] Deduped words count: {len(deduped)}")
            try:
                aligned = align_words_with_speakers(deduped, diar, cfg)
                print(f"[DEBUG] Alignment successful. Segments: {len(aligned.get('segments', []))}")
            except Exception as e:
                print(f"[ERROR] Word alignment failed: {e}")
                import traceback
                traceback.print_exc()
                # Fallback: create basic segments without speaker alignment
                aligned = create_basic_segments(deduped, language or "unknown")
            print("[DEBUG] Word alignment completed")
        else:
            print("[DEBUG] No diarization results, creating basic segments...")
            aligned = create_basic_segments(deduped, language or "unknown")

        print(f"[DEBUG] Aligned result: {len(aligned.get('segments', []))} segments")

        # 6) Normalize shape to match expected schema
        print("[DEBUG] Normalizing output...")
        segments = normalize_segments(aligned)
        
        # Keep raw diar labels for post-processing
        speakers = collect_speakers(aligned)
        print(f"[DEBUG] Raw speakers: {speakers}")
        
        # Readable paragraphs (raw speaker labels)
        try:
            paras = paragraphize(segments, gap_sec=1.0, max_chars=800)
            print(f"[DEBUG] Created {len(paras)} readable paragraphs")
        except Exception as e:
            print(f"[ERROR] Paragraphization failed: {e}")
            import traceback
            traceback.print_exc()
            # Fallback: create basic paragraphs
            paras = [{"text": " ".join(w["word"] for w in deduped), "speaker": "UNKNOWN", "start": 0, "end": 0}]
        
        # Keep JSON for machines, but use paragraphs for final text
        try:
            final_text = " ".join(p["text"] for p in paras).strip()
            print(f"[DEBUG] Final text length: {len(final_text)} characters")
            print(f"[DEBUG] Final segments: {len(segments)}")
            print(f"[DEBUG] Final speakers: {speakers}")
            print(f"[DEBUG] Final paragraphs: {len(paras)}")
        except Exception as e:
            print(f"[ERROR] Final text assembly failed: {e}")
            import traceback
            traceback.print_exc()
            final_text = "Error in text assembly"
        
        result = {
            "ok": True,
            "model": cfg.model,
            "device": cfg.device,
            "language": language or "unknown",
            "text": final_text,
            "speakers": speakers,
            "segments": segments,
            "paragraphs": paras,  # Raw speaker labels for post-processing
            "raw_speakers": speakers  # Raw diarization labels
        }
        
        print(f"[DEBUG] Returning result with keys: {list(result.keys())}")
        print(f"[DEBUG] Result text length: {len(result.get('text', ''))}")
        print(f"[DEBUG] Result segments count: {len(result.get('segments', []))}")
        print(f"[DEBUG] Result paragraphs count: {len(result.get('paragraphs', []))}")
        
        # Optional belt-and-suspenders: ensure no GPU objects linger as locals
        try:
            del aligned, segments, merged_words  # any big temporaries
        except Exception:
            pass

    finally:
        print(f"[DEBUG] Entering cleanup phase for temp dir: {tmpdir}")
        print(f"[DEBUG] Temp dir exists: {os.path.exists(tmpdir)}")
        try:
            _cleanup_temp_directory(tmpdir)
        except Exception as e:
            print(f"[WARNING] Failed to cleanup temp directory {tmpdir}: {e}")
        print(f"[DEBUG] Cleanup phase completed")
    
    print(f"[DEBUG] Finally block completed, returning result")
    return result


def _cleanup_diarization_temp(diar_src: str):
    """Clean up diarization temporary files safely."""
    parent = Path(diar_src).parent
    try:
        # Add current directory to path if not already there
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        
        from core.tools.devops.safe_file_ops import safe_remove_directory
        # Extra safety: only delete dirs with our prefix in temp directory
        if (parent.name.startswith("asr_diar_") and 
            parent.parent == Path(tempfile.gettempdir())):
            safe_remove_directory(parent, ignore_errors=True)
            print(f"[DEBUG] Cleaned up diarization temp: {parent}")
        else:
            print(f"[WARNING] Skipping cleanup of non-temp path: {parent}")
    except Exception as e:
        print(f"[WARNING] Failed to cleanup diarization temp: {e}")
        # Fallback: use standard cleanup
        try:
            import shutil
            shutil.rmtree(parent, ignore_errors=True)
            print(f"[DEBUG] Fallback diarization cleanup completed for {parent}")
        except Exception as fallback_e:
            print(f"[WARNING] Fallback diarization cleanup also failed: {fallback_e}")


def _cleanup_temp_directory(tmpdir: str):
    """Clean up temporary directory safely."""
    try:
        # Add current directory to path if not already there
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        
        from core.tools.devops.safe_file_ops import safe_cleanup_temp_directory
        print(f"[DEBUG] Attempting safe cleanup of {tmpdir}")
        cleanup_result = safe_cleanup_temp_directory(tmpdir, ignore_errors=True)
        print(f"[DEBUG] Safe cleanup result: {cleanup_result}")
    except Exception as e:
        print(f"[WARNING] Failed to cleanup temp directory {tmpdir}: {e}")
        # Fallback: use standard cleanup
        try:
            import shutil
            print(f"[DEBUG] Attempting fallback cleanup with shutil.rmtree")
            shutil.rmtree(tmpdir, ignore_errors=True)
            print(f"[DEBUG] Fallback cleanup completed for {tmpdir}")
        except Exception as fallback_e:
            print(f"[WARNING] Fallback cleanup also failed: {fallback_e}")


# ---------- CLI entry (optional) ----------
if __name__ == "__main__":
    print(f"[DEBUG] Main function started")
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    p.add_argument("--model", default="large-v3")
    p.add_argument("--device", default="cuda")
    p.add_argument("--compute-type", default="float16")
    p.add_argument("--chunk-sec", type=int, default=600)
    p.add_argument("--overlap-sec", type=int, default=4)
    p.add_argument("--language", default="en", help="Language code (default: en for English)")
    p.add_argument("--task", default="transcribe", choices=["transcribe", "translate"], 
                   help="Task type: transcribe (preserve original language) or translate (force English output)")
    p.add_argument("--no-diarize", action="store_true")
    p.add_argument("--min-speakers", type=int, default=None)
    p.add_argument("--max-speakers", type=int, default=None)
    p.add_argument("--interviewer-hint", type=str, default=None, help="Force specific speaker as Interviewer (e.g., SPEAKER_00)")
    p.add_argument("--smoothing-window", type=float, default=1.5, help="Seconds for majority vote window (increased from 1.2)")
    p.add_argument("--min-turn-duration", type=float, default=0.8, help="Minimum seconds per speaker turn (decreased from 1.0)")
    p.add_argument("--hysteresis", type=float, default=0.3, help="Seconds of evidence needed to switch speakers (decreased from 0.5)")
    p.add_argument("--segment-gap", type=float, default=1.0, help="Seconds between words to break segments (decreased from 1.0)")
    p.add_argument("--out", default=None, help="Output file path (default: auto-generated in transcripts folder)")
    p.add_argument("--require-cuda", action="store_true")
    args = p.parse_args()

    # Plumb through via env (simple)
    if args.require_cuda:
        os.environ["REQUIRE_DIAR_CUDA"] = "1"
    
    cfg = PipelineConfig(
        model=args.model, device=args.device, compute_type=args.compute_type,
        chunk_sec=args.chunk_sec, overlap_sec=args.overlap_sec,
        language=args.language, task=args.task, diarize=not args.no_diarize,
        min_speakers=args.min_speakers, max_speakers=args.max_speakers,
        smoothing_window=args.smoothing_window,
        min_turn_duration=args.min_turn_duration,
        hysteresis=args.hysteresis,
        segment_gap=args.segment_gap
    )
    print(f"[DEBUG] Starting transcription with config: chunk_sec={cfg.chunk_sec}, overlap_sec={cfg.overlap_sec}")
    try:
        print(f"[DEBUG] About to call transcribe_long_audio function")
        res = transcribe_long_audio(args.audio, cfg)
        print(f"[DEBUG] transcribe_long_audio function returned successfully")
        print(f"[DEBUG] Transcription completed. Result type: {type(res)}")
        print(f"[DEBUG] Result 'ok' status: {res.get('ok', 'MISSING')}")
        print(f"[DEBUG] Continuing to file writing section...")
    except Exception as e:
        print(f"[ERROR] Transcription failed in main: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Set up output paths using organized folder structure
    if args.out is None:
        # Auto-generate output path in transcripts folder
        recording_name = os.path.splitext(os.path.basename(args.audio))[0]
        output_dir = os.path.join("data", "transcripts", "transcripts", recording_name)
        os.makedirs(output_dir, exist_ok=True)
        args.out = os.path.join(output_dir, f"{recording_name}_transcript.json")
    
    # Write main JSON output
    print(f"[DEBUG] About to write main output to: {args.out}")
    print(f"[DEBUG] Output directory exists: {os.path.exists(os.path.dirname(args.out) or '.')}")
    print(f"[DEBUG] Current working directory: {os.getcwd()}")
    print(f"[DEBUG] Result keys: {list(res.keys()) if isinstance(res, dict) else 'Not a dict'}")
    
    try:
        print(f"[DEBUG] About to write JSON to: {args.out}")
        print(f"[DEBUG] JSON content preview: {str(res)[:200]}...")
        export_json(res, args.out)
        print(f"[DEBUG] Successfully wrote {args.out}")
        print(f"[DEBUG] File size: {os.path.getsize(args.out)} bytes")
        print(f"[DEBUG] File exists: {os.path.exists(args.out)}")
    except Exception as e:
        print(f"[ERROR] Failed to write {args.out}: {e}")
        import traceback
        traceback.print_exc()
    
    # Auto-export sidecar files (SRT and DOCX)
    print(f"[DEBUG] Checking sidecar export conditions: ok={res.get('ok')}, paragraphs={len(res.get('paragraphs', []))}")
    if res.get("ok") and res.get("paragraphs"):
        base = os.path.splitext(args.out)[0]
        export_sidecar_files(res, base)
    else:
        print(f"[DEBUG] Skipping sidecar exports - conditions not met")
    
    print(f"[DEBUG] Main function completed successfully")
