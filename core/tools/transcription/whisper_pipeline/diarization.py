#!/usr/bin/env python3
"""
Diarization utilities for the Whisper transcription pipeline.
Handles PyAnnote integration and speaker diarization logic.
"""

import os
import json
import subprocess
import sys
from typing import Dict, Any, Optional


def _diarize_subprocess(src_wav: str, use_cuda: bool, min_spk, max_spk) -> dict:
    """
    Run PyAnnote in a fresh Python process; return {'segments': [...]}.
    Separate process = separate CUDA context; no allocator residue.
    """
    code = r"""
# --- Torch 2.6+ checkpoint compatibility shim (diar subprocess only) ---
import torch

# 1) Keep earlier allowlist (harmless on 2.5; helpful on 2.6+)
try:
    from torch.serialization import add_safe_globals
    add_safe_globals([torch.torch_version.TorchVersion])
except Exception:
    pass

# 2) Force pre-2.6 behavior globally for this process
#    (trusted checkpoints; avoids endless allowlisting of pyannote classes)
_torch_load_orig = torch.load
def _torch_load_compat(*args, **kwargs):
    kwargs.setdefault("weights_only", False)
    return _torch_load_orig(*args, **kwargs)
torch.load = _torch_load_compat
# --- end shim ---

import os, sys, json, warnings, shutil
from pathlib import Path
warnings.filterwarnings("ignore")
src = sys.argv[1]
use_cuda = sys.argv[2] == "1"
min_spk = None if sys.argv[3]=="None" else int(sys.argv[3])
max_spk = None if sys.argv[4]=="None" else int(sys.argv[4])

tok = os.environ.get("HUGGINGFACE_READ") or os.environ.get("HF_READ")
if not tok:
    print("ERR: Missing HF token", file=sys.stderr)
    print("Available env vars:", [k for k in os.environ.keys() if 'HF' in k or 'HUGGING' in k], file=sys.stderr)
    sys.exit(2)

from pyannote.audio import Pipeline
pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=tok)

if use_cuda:
    import torch
    if torch.cuda.is_available():
        try:
            pipe.to(torch.device("cuda"))
        except Exception as e:
            print(f"WARN: CUDA move failed: {e}", file=sys.stderr)

dia = pipe(src, **({} if min_spk is None else {"min_speakers": min_spk}),
                **({} if max_spk is None else {"max_speakers": max_spk}))

# robust segment extraction
segs=[]
try:
    for turn, _, spk in dia.itertracks(yield_label=True):
        segs.append({"start": float(turn.start), "end": float(turn.end), "speaker": str(spk)})
except Exception:
    if hasattr(dia, "get_timeline"):
        for seg in dia.get_timeline():
            segs.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label","UNKNOWN"))})

print(json.dumps({"segments": segs}))
"""
    env = os.environ.copy()
    # optional: restrict torch allocator behavior if you've customized it elsewhere
    # env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    proc = subprocess.run(
        [sys.executable, "-c", code, src_wav, "1" if use_cuda else "0",
         str(min_spk), str(max_spk)],
        capture_output=True, text=True, env=env
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Diar subprocess failed: {proc.stderr.strip()}")
    try:
        return json.loads(proc.stdout)
    except Exception as e:
        raise RuntimeError(f"Bad diar JSON: {e}\nSTDOUT={proc.stdout[:400]}")


class _DiarObj:
    """Adapter to convert simple segments -> fake 'diarization' object for existing aligner."""
    def __init__(self, segs): 
        self._segs = segs
    
    def itertracks(self, yield_label=True):
        # yield ((start,end), None, speaker)-like API adapter
        class T: 
            def __init__(self,s,e): 
                self.start=s; 
                self.end=e
        for s in self._segs:
            yield (T(s["start"], s["end"]), None, s["speaker"])


def run_diarization(src_wav: str, use_cuda: bool, min_spk: Optional[int], max_spk: Optional[int]) -> _DiarObj:
    """
    Run diarization and return a diarization object.
    
    Args:
        src_wav: Path to WAV file for diarization
        use_cuda: Whether to use CUDA for diarization
        min_spk: Minimum number of speakers
        max_spk: Maximum number of speakers
        
    Returns:
        _DiarObj: Diarization object compatible with alignment functions
    """
    print("[DEBUG] Running diarization in subprocess...")
    
    # If caller didn't set speaker count, force a tight range to avoid over-clustering
    min_spk = min_spk if min_spk is not None else 2
    max_spk = max_spk if max_spk is not None else min_spk
    print(f"[DEBUG] Constraining diarization to {min_spk}-{max_spk} speakers")
    
    diar_json = _diarize_subprocess(
        src_wav,
        use_cuda=use_cuda,
        min_spk=min_spk,
        max_spk=max_spk
    )
    print(f"[DEBUG] Subprocess diarization completed: {len(diar_json.get('segments', []))} segments")

    # Convert simple segments -> fake "diarization" object for existing aligner
    diar = _DiarObj(diar_json.get("segments", []))
    print("[DEBUG] Diarization adapter created successfully")
    
    return diar
