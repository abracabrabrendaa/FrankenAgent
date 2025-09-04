import torch
import numpy as np
import tempfile
import wave
import os
import importlib.util
import sys
from pathlib import Path

venv = Path(sys.prefix)
import os, sys
from pathlib import Path

venv = Path(sys.prefix)
nvidia_root = venv / r"Lib\site-packages\nvidia"
dll_dirs = [
    nvidia_root / "cudnn" / "bin",        # cudnn_ops_infer64_8.dll
    nvidia_root / "cublas" / "bin",       # cublas64_12.dll, etc.
    nvidia_root / "cuda_nvrtc" / "bin",   # nvrtc64_*.dll
]

# Prepend to PATH for libs that use the process search path
os.environ["PATH"] = ";".join([str(d) for d in dll_dirs if d.exists()]) + ";" + os.environ["PATH"]

# Also register with the Windows loader (Python 3.8+)
for d in dll_dirs:
    if d.exists() and hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(d))

# Quick assert: can we load cuDNN directly?
try:
    import ctypes
    ctypes.WinDLL("cudnn_ops64_9.dll")  # Updated to match actual DLL version
except OSError as e:
    raise RuntimeError(f"cuDNN not visible to loader: {e}")


from faster_whisper import WhisperModel
m = WhisperModel("small", device="cuda", compute_type="float16")
print("Model ready")
def create_test_audio():
    """Create a short test audio file"""
    # Create 3 seconds of sine wave audio
    sample_rate = 16000
    duration = 3
    frequency = 440  # A4 note
    
    t = np.linspace(0, duration, sample_rate * duration)
    audio_data = np.sin(2 * np.pi * frequency * t) * 0.5
    audio_data = (audio_data * 32767).astype(np.int16)
    
    # Save as WAV file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    with wave.open(temp_file.name, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())
    
    return temp_file.name

print("=== Extended CUDA Test ===")

print("1. Testing PyTorch...")
print(f"✓ PyTorch loaded: {torch.__version__}")

print("2. Testing CUDA...")
assert torch.cuda.is_available()
x = torch.tensor([1.0]).cuda()
print(f"✓ CUDA works: {x.device}")

print("3. Testing faster-whisper import...")
from faster_whisper import WhisperModel
print("✓ faster-whisper imported")

print("4. Testing faster-whisper model loading...")
model = WhisperModel("tiny", device="cuda", compute_type="float32")
print("✓ faster-whisper model loaded")

print("5. Creating test audio...")
test_audio = create_test_audio()
print(f"✓ Test audio created: {test_audio}")

print("6. Testing faster-whisper transcription...")
try:
    segments, info = model.transcribe(test_audio, language="en")
    print("✓ faster-whisper transcription started")
    
    # Try to get first segment - convert to list first to avoid iterator issues
    segments_list = list(segments)
    if segments_list:
        first_segment = segments_list[0]
        print(f"✓ Got transcription: '{first_segment.text}'")
    else:
        print("✓ Transcription completed (no speech detected)")
        
except Exception as e:
    print(f"✗ faster-whisper transcription failed: {e}")
    import traceback
    traceback.print_exc()

print("7. Testing pyannote import...")
Pipeline = None
try:
    from pyannote.audio import Pipeline
    print("✓ pyannote imported")
except Exception as e:
    print(f"✗ pyannote import failed: {e}")

print("8. Testing pyannote pipeline loading...")
try:
    # Note: This requires HF token, will likely fail but let's see the error
    if Pipeline is not None:
        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1")
        print("✓ pyannote pipeline loaded")
    else:
        print("✗ Pipeline not available")
except Exception as e:
    print(f"✗ pyannote pipeline loading failed (expected without HF token): {e}")

print("9. Cleanup...")
try:
    os.unlink(test_audio)
    print("✓ Test audio file cleaned up")
except:
    pass

print("\n=== Test Complete ===")
print("If you got the cuDNN error, it should show above at step 6.")