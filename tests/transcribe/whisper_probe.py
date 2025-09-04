import os
os.environ["CT2_VERBOSE"] = "1"          # CTranslate2 verbose runtime logs
# os.environ["CUDA_LAUNCH_BLOCKING"] = "1"  # (optional) serialize CUDA kernels; slower but clearer errors
import os, sys
from pathlib import Path

# --- inject cuDNN/cuBLAS from the venv (pip-installed NVIDIA wheels) ---
venv = Path(sys.prefix)
nvidia_root = venv / r"Lib\site-packages\nvidia"
dll_dirs = [
    nvidia_root / "cudnn" / "bin",       # cudnn_ops_infer64_8.dll lives here
    nvidia_root / "cublas" / "bin",      # cublas64_12.dll etc.
    nvidia_root / "cuda_nvrtc" / "bin",  # nvrtc64_*.dll
]
prepend = ";".join(str(d) for d in dll_dirs if d.exists())
if prepend:
    os.environ["PATH"] = prepend + ";" + os.environ.get("PATH", "")
if hasattr(os, "add_dll_directory"):
    for d in dll_dirs:
        if d.exists():
            os.add_dll_directory(str(d))
# -----------------------------------------------------------------------

os.environ["CT2_VERBOSE"] = "1"
from faster_whisper import WhisperModel

AUDIO = "test_5min.wav"  # same audio your pipeline uses

print("🧪 whisper-only probe starting...")
model = WhisperModel(
    "large-v3",
    device="cuda",
    compute_type="int8_float16",  # safer than pure fp16 on 12GB
    device_index=0
)
print("✅ model constructed")

segments, info = model.transcribe(
    AUDIO,
    word_timestamps=True,
    vad_filter=False,      # keep the path simple
    beam_size=1            # avoid heavy search
)
print("✅ transcribe() returned generator")

# force iterate to execute kernels
nseg = 0
for s in segments:
    nseg += 1
print(f"✅ iterated segments: {nseg}")
print("✅ whisper-only probe finished")
