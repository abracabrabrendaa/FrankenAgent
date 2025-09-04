import os, sys, json, warnings
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

# show warnings so we know what's happening
warnings.filterwarnings("default")

AUDIO = Path("test_5min.wav")  # 5-minute WAV for rapid testing
if not AUDIO.exists():
    print("❌ Missing test_5min.wav. Convert your MKV to WAV first.")
    sys.exit(2)

# must be set (or HF_READ). load .env if you rely on it.
tok = os.environ.get("HUGGINGFACE_READ") or os.environ.get("HF_READ")
if not tok:
    print("❌ Missing HUGGINGFACE_READ/HF_READ env var for PyAnnote.")
    sys.exit(3)

print("🧪 PyAnnote diarization probe (CUDA) - 5min test")
print("  file:", AUDIO)
print("  HF token present:", bool(tok))

# comment out CPU forcing lines from step 1
# os.environ["CUDA_VISIBLE_DEVICES"] = ""
# os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

from pyannote.audio import Pipeline
pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=tok)

# move to CUDA if available
import torch
if torch.cuda.is_available():
    try:
        pipe.to(torch.device("cuda"))
        print("🚀 Moved pipeline to CUDA")
    except Exception as e:
        print("⚠️ CUDA move failed, staying on CPU:", e)
else:
    print("⚠️ CUDA not available, staying on CPU")

# run diarization
dia = pipe(str(AUDIO))
# Extract segments in a version-resilient way
def to_segments(diar):
    segs = []
    # method 1: itertracks
    try:
        for turn, _, speaker in diar.itertracks(yield_label=True):
            segs.append({"start": float(turn.start), "end": float(turn.end), "speaker": str(speaker)})
        return segs
    except Exception:
        pass
    # method 2: timeline with labels (fallbacks)
    if hasattr(diar, "get_timeline"):
        for seg in diar.get_timeline():
            segs.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label", "UNKNOWN"))})
        return segs
    if hasattr(diar, "segments"):
        for seg in diar.segments:
            segs.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label", "UNKNOWN"))})
        return segs
    return segs

segs = to_segments(dia)
print(f"✅ CUDA diarization produced {len(segs)} segments")
print(json.dumps(segs[:5], indent=2))  # preview first 5
